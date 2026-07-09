"""ATS JSON source connector."""

from __future__ import annotations

import json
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

ATS_FIELD_MAPPINGS: dict[str, str] = {
    "candidateName": "full_name",
    "name": "full_name",
    "fullName": "full_name",
    "email": "emails",
    "emailAddress": "emails",
    "emailAddresses": "emails",
    "phone": "phones",
    "phoneNumber": "phones",
    "phoneNumbers": "phones",
    "mobilePhone": "phones",
    "currentCompany": "current_company",
    "company": "current_company",
    "employer": "current_company",
    "currentTitle": "title",
    "title": "title",
    "jobTitle": "title",
    "position": "title",
    "location": "location",
    "city": "location",
    "address": "location",
    "skills": "skills",
    "skillSet": "skills",
    "technologies": "skills",
    "linkedinUrl": "linkedin",
    "linkedin": "linkedin",
    "githubUrl": "github",
    "github": "github",
    "portfolioUrl": "portfolio",
    "website": "portfolio",
    "summary": "headline",
    "headline": "headline",
    "bio": "headline",
    "yearsOfExperience": "years_experience",
    "totalExperience": "years_experience",
    "experience": "experience",
    "workHistory": "experience",
    "employment": "experience",
    "education": "education",
    "educationHistory": "education",
    "degrees": "education",
}


class ATSJSONConnector(SourceConnector):
    """Connector for ATS JSON export files."""

    source_type = SourceType.ATS_JSON
    connector_name = "ats_json"
    DEFAULT_WEIGHT = 0.95

    def load(self, source_path: Path, **kwargs: Any) -> dict[str, Any] | list[dict[str, Any]]:
        """Load ATS JSON file."""
        if not source_path.exists():
            raise ConnectorError(
                f"JSON file not found: {source_path}",
                connector=self.connector_name,
            )

        with source_path.open(encoding="utf-8") as f:
            return json.load(f)

    def validate(self, raw_data: dict[str, Any] | list[dict[str, Any]]) -> list[str]:
        """Validate ATS JSON structure."""
        errors: list[str] = []

        if isinstance(raw_data, list):
            if not raw_data:
                errors.append("JSON array is empty")
            return errors

        if isinstance(raw_data, dict):
            if "candidates" in raw_data:
                if not raw_data["candidates"]:
                    errors.append("Candidates array is empty")
            elif not any(k in raw_data for k in ("name", "fullName", "email", "candidateName")):
                errors.append("JSON missing required candidate fields")
            return errors

        errors.append(f"Unexpected data type: {type(raw_data)}")
        return errors

    def extract(
        self,
        raw_data: dict[str, Any] | list[dict[str, Any]],
        *,
        source_path: Path | None = None,
    ) -> ExtractionResult:
        """Extract candidates from ATS JSON."""
        import time

        start = time.perf_counter()
        metadata = self.metadata(source_path) if source_path else self._default_metadata()
        metadata.weight = self.DEFAULT_WEIGHT

        records = self._get_records(raw_data)
        metadata.raw_record_count = len(records)

        candidates: list[ExtractedCandidate] = []
        warnings: list[str] = []

        for i, record in enumerate(records):
            try:
                candidate = self._extract_record(record, metadata)
                candidates.append(candidate)
            except Exception as e:
                warnings.append(f"Record {i + 1}: Failed to extract - {e}")

        duration = (time.perf_counter() - start) * 1000

        return ExtractionResult(
            candidates=candidates,
            metadata=metadata,
            warnings=warnings,
            duration_ms=duration,
        )

    def _get_records(self, raw_data: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Normalize input to list of candidate records."""
        if isinstance(raw_data, list):
            return raw_data
        if "candidates" in raw_data:
            return raw_data["candidates"]
        return [raw_data]

    def _extract_record(self, record: dict[str, Any], metadata: Any) -> ExtractedCandidate:
        """Extract a single ATS record."""
        fields: dict[str, ExtractedField] = {}

        for ats_field, value in record.items():
            if value is None:
                continue

            canonical = ATS_FIELD_MAPPINGS.get(ats_field, ats_field)

            if canonical in ("experience", "education"):
                fields[canonical] = ExtractedField(
                    name=canonical,
                    value=value if isinstance(value, list) else [value],
                    confidence=metadata.weight,
                    raw_value=value,
                )
            elif canonical in ("emails", "phones", "skills"):
                if isinstance(value, list):
                    items = value
                elif isinstance(value, str):
                    items = [v.strip() for v in value.split(",") if v.strip()]
                else:
                    items = [str(value)]
                fields[canonical] = ExtractedField(
                    name=canonical,
                    value=items,
                    confidence=metadata.weight,
                    raw_value=value,
                )
            else:
                fields[canonical] = ExtractedField(
                    name=canonical,
                    value=str(value).strip() if not isinstance(value, (list, dict)) else value,
                    confidence=metadata.weight,
                    raw_value=value,
                )

        return ExtractedCandidate(
            source_metadata=metadata,
            fields=fields,
            extraction_method="ats_json_parse",
        )

    def _default_metadata(self) -> Any:
        from candidate_transformer.models import SourceMetadata

        return SourceMetadata(
            source_type=self.source_type,
            source_id="ats_inline",
            connector=self.connector_name,
            weight=self.DEFAULT_WEIGHT,
        )
