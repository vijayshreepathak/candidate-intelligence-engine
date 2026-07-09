"""Recruiter CSV source connector."""

from __future__ import annotations

import csv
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

COLUMN_MAPPINGS: dict[str, str] = {
    "name": "full_name",
    "full_name": "full_name",
    "candidate_name": "full_name",
    "email": "emails",
    "email_address": "emails",
    "phone": "phones",
    "phone_number": "phones",
    "mobile": "phones",
    "current_company": "current_company",
    "company": "current_company",
    "employer": "current_company",
    "title": "title",
    "job_title": "title",
    "current_title": "title",
    "location": "location",
    "city": "location",
    "skills": "skills",
    "skill": "skills",
    "linkedin": "linkedin",
    "linkedin_url": "linkedin",
    "github": "github",
    "github_username": "github",
    "notes": "notes",
    "headline": "headline",
    "years_experience": "years_experience",
    "experience_years": "years_experience",
}


class RecruiterCSVConnector(SourceConnector):
    """Connector for recruiter CSV files."""

    source_type = SourceType.RECRUITER_CSV
    connector_name = "recruiter_csv"
    DEFAULT_WEIGHT = 0.90

    def load(self, source_path: Path, **kwargs: Any) -> list[dict[str, str]]:
        """Load CSV file into list of row dicts."""
        if not source_path.exists():
            raise ConnectorError(
                f"CSV file not found: {source_path}",
                connector=self.connector_name,
            )

        with source_path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return [dict(row) for row in reader]

    def validate(self, raw_data: list[dict[str, str]]) -> list[str]:
        """Validate CSV data structure."""
        errors: list[str] = []
        if not raw_data:
            errors.append("CSV file is empty")
            return errors

        headers = set(raw_data[0].keys())
        normalized_headers = {h.lower().strip().replace(" ", "_") for h in headers}

        has_name = any(h in normalized_headers for h in ("name", "full_name", "candidate_name"))
        has_email = any(h in normalized_headers for h in ("email", "email_address"))

        if not has_name and not has_email:
            errors.append("CSV must have at least a name or email column")

        return errors

    def extract(self, raw_data: list[dict[str, str]], *, source_path: Path | None = None) -> ExtractionResult:
        """Extract candidates from CSV rows."""
        import time

        start = time.perf_counter()
        metadata = self.metadata(source_path) if source_path else self._default_metadata()
        metadata.weight = self.DEFAULT_WEIGHT
        metadata.raw_record_count = len(raw_data)

        candidates: list[ExtractedCandidate] = []
        warnings: list[str] = []

        for i, row in enumerate(raw_data):
            try:
                candidate = self._extract_row(row, metadata, row_index=i)
                candidates.append(candidate)
            except Exception as e:
                warnings.append(f"Row {i + 1}: Failed to extract - {e}")

        duration = (time.perf_counter() - start) * 1000

        return ExtractionResult(
            candidates=candidates,
            metadata=metadata,
            warnings=warnings,
            duration_ms=duration,
        )

    def _extract_row(
        self,
        row: dict[str, str],
        metadata: Any,
        *,
        row_index: int,
    ) -> ExtractedCandidate:
        """Extract a single CSV row into an ExtractedCandidate."""
        fields: dict[str, ExtractedField] = {}

        for csv_col, value in row.items():
            if not value or not value.strip():
                continue

            normalized_col = csv_col.lower().strip().replace(" ", "_")
            canonical_field = COLUMN_MAPPINGS.get(normalized_col, normalized_col)

            if canonical_field in ("emails", "phones", "skills"):
                items = [v.strip() for v in value.replace(";", ",").split(",") if v.strip()]
                fields[canonical_field] = ExtractedField(
                    name=canonical_field,
                    value=items,
                    confidence=metadata.weight,
                    raw_value=value,
                )
            else:
                fields[canonical_field] = ExtractedField(
                    name=canonical_field,
                    value=value.strip(),
                    confidence=metadata.weight,
                    raw_value=value,
                )

        return ExtractedCandidate(
            source_metadata=metadata,
            fields=fields,
            extraction_method="csv_row_parse",
        )

    def _default_metadata(self) -> Any:
        from candidate_transformer.models import SourceMetadata

        return SourceMetadata(
            source_type=self.source_type,
            source_id="csv_inline",
            connector=self.connector_name,
            weight=self.DEFAULT_WEIGHT,
        )
