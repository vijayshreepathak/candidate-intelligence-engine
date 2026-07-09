"""Recruiter notes source connector."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from candidate_transformer.connectors.base import SourceConnector
from candidate_transformer.exceptions import ConnectorError
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    ExtractionResult,
    SourceType,
)
from candidate_transformer.utils import extract_emails_from_text, normalize_whitespace


class RecruiterNotesConnector(SourceConnector):
    """Connector for free-text recruiter notes."""

    source_type = SourceType.RECRUITER_NOTES
    connector_name = "recruiter_notes"
    DEFAULT_WEIGHT = 0.55

    def load(self, source_path: Path, **kwargs: Any) -> str:
        """Load notes from text file."""
        if not source_path.exists():
            raise ConnectorError(
                f"Notes file not found: {source_path}",
                connector=self.connector_name,
            )

        with source_path.open(encoding="utf-8") as f:
            return f.read()

    def validate(self, raw_data: str) -> list[str]:
        """Validate notes content."""
        errors: list[str] = []
        if not raw_data or len(raw_data.strip()) < 10:
            errors.append("Notes file is too short or empty")
        return errors

    def extract(self, raw_data: str, *, source_path: Path | None = None) -> ExtractionResult:
        """Extract structured data from recruiter notes."""
        import time

        start = time.perf_counter()
        metadata = self.metadata(source_path) if source_path else self._default_metadata()
        metadata.weight = self.DEFAULT_WEIGHT

        text = normalize_whitespace(raw_data)
        fields: dict[str, ExtractedField] = {}

        name_match = re.search(
            r"(?:candidate|name|applicant)\s*[:=]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})(?=\s*(?:email|phone|skills?|rating|notes)\s*[:=]|\s*$)",
            raw_data,
            re.IGNORECASE,
        )
        if name_match:
            fields["full_name"] = ExtractedField(
                name="full_name",
                value=name_match.group(1),
                confidence=metadata.weight * 0.8,
            )

        emails = extract_emails_from_text(text)
        if emails:
            fields["emails"] = ExtractedField(
                name="emails",
                value=emails,
                confidence=metadata.weight * 0.7,
            )

        skills_match = re.search(
            r"(?:skills?|technologies|tech\s+stack)\s*[:=]\s*(.+?)(?:\.|$|\n)",
            text,
            re.IGNORECASE,
        )
        if skills_match:
            skills = [s.strip() for s in re.split(r"[,;|]", skills_match.group(1)) if s.strip()]
            fields["skills"] = ExtractedField(
                name="skills",
                value=skills,
                confidence=metadata.weight * 0.6,
            )

        rating_match = re.search(r"(?:rating|score|recommendation)\s*[:=]\s*(\d+(?:\.\d+)?)", text, re.I)
        notes_summary = text[:500] if len(text) > 500 else text
        fields["notes"] = ExtractedField(
            name="notes",
            value={
                "summary": notes_summary,
                "rating": float(rating_match.group(1)) if rating_match else None,
            },
            confidence=metadata.weight,
        )

        candidate = ExtractedCandidate(
            source_metadata=metadata,
            fields=fields,
            extraction_method="notes_regex_extraction",
        )

        duration = (time.perf_counter() - start) * 1000

        return ExtractionResult(
            candidates=[candidate],
            metadata=metadata,
            duration_ms=duration,
        )

    def _default_metadata(self) -> Any:
        from candidate_transformer.models import SourceMetadata

        return SourceMetadata(
            source_type=self.source_type,
            source_id="notes_inline",
            connector=self.connector_name,
            weight=self.DEFAULT_WEIGHT,
        )
