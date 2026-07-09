"""Validation engine for schema and data integrity."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft7Validator

from candidate_transformer.models import (
    CanonicalCandidate,
    MissingStrategy,
    ProjectionConfig,
    ProjectionResult,
    ValidationResult,
)

ISO_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
E164_RE = re.compile(r"^\+\d{7,15}$")
YYYY_MM_RE = re.compile(r"^\d{4}(-\d{2})?$")


class ValidationEngine:
    """Validate internal models, projections, and configs."""

    def validate_canonical(self, candidate: CanonicalCandidate) -> ValidationResult:
        """Validate a canonical candidate model."""
        errors: list[str] = []
        warnings: list[str] = []
        validated = 0

        if not candidate.candidate_id:
            errors.append("candidate_id is required")

        if not candidate.full_name and not candidate.emails:
            warnings.append("Profile has neither name nor email")

        if candidate.emails:
            for email in candidate.emails:
                if "@" not in email:
                    warnings.append(f"Invalid email format: {email}")
                validated += 1

        if candidate.phones:
            for phone in candidate.phones:
                if not E164_RE.match(phone):
                    warnings.append(f"Phone not in E.164 format: {phone}")
                validated += 1

        if candidate.location and candidate.location.country_code:
            if not ISO_COUNTRY_RE.match(candidate.location.country_code):
                warnings.append(
                    f"country_code not ISO Alpha-2: {candidate.location.country_code}"
                )

        for edu in candidate.education:
            if edu.institution.lower() in ("unknown", "n/a"):
                warnings.append(f"Invalid education institution: {edu.institution}")

        for exp in candidate.experience:
            if exp.end_date and str(exp.end_date).lower() in ("present", "current"):
                warnings.append(f"Experience end_date should be null when current: {exp.company}")
            if exp.is_current and exp.end_date:
                warnings.append(f"Current job should have null end_date: {exp.company}")

        skill_names = [s.canonical_name.lower() for s in candidate.skills]
        if len(skill_names) != len(set(skill_names)):
            warnings.append("Duplicate canonical skills detected")

        if candidate.overall_confidence < 0 or candidate.overall_confidence > 1:
            errors.append(f"Invalid overall_confidence: {candidate.overall_confidence}")

        validated += len(candidate.field_confidences)

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_fields=validated,
        )

    def validate_config_checklist(self, config: ProjectionConfig) -> list[dict[str, Any]]:
        """Return detailed validation checklist for config UI."""
        checks: list[dict[str, Any]] = []

        schema_ok = bool(config.version and config.fields)
        checks.append({
            "name": "Config Schema",
            "passed": schema_ok,
            "detail": f"version={config.version}, {len(config.fields)} fields" if schema_ok else "Missing version or fields",
        })

        required_ok = all(
            not (f.on_missing == MissingStrategy.ERROR and not f.from_path)
            for f in config.fields
        )
        checks.append({
            "name": "Required Fields",
            "passed": required_ok,
            "detail": "Fields with on_missing=error have source paths",
        })

        mapping_ok = all(f.from_path for f in config.fields)
        checks.append({
            "name": "Projection Mapping",
            "passed": mapping_ok,
            "detail": "Every field has a 'from' canonical path",
        })

        types_ok = all(f.type for f in config.fields)
        checks.append({
            "name": "Output Types",
            "passed": types_ok,
            "detail": "All fields declare output types",
        })

        missing_ok = config.on_missing_default in ("null", "omit", "error")
        checks.append({
            "name": "Missing Field Policy",
            "passed": missing_ok,
            "detail": f"Default on_missing={config.on_missing_default}",
        })

        paths_ok = all("." not in f.from_path[:1] for f in config.fields if f.from_path)
        checks.append({
            "name": "Canonical Paths",
            "passed": paths_ok,
            "detail": "Paths reference canonical model fields",
        })

        norm_ok = True
        for f in config.fields:
            if f.normalize and f.normalize not in ("email", "phone", "E164", "skill", "country", "date"):
                norm_ok = False
        checks.append({
            "name": "Normalization Rules",
            "passed": norm_ok,
            "detail": "Per-field normalizers are recognized",
        })

        base_result = self.validate_config(config)
        checks.append({
            "name": "Final JSON Schema",
            "passed": base_result.valid,
            "detail": f"{base_result.validated_fields} fields validated" if base_result.valid else "; ".join(base_result.errors[:2]),
        })

        return checks

    def validate_output_data(self, data: dict[str, Any]) -> ValidationResult:
        """Validate final projected output for assignment compliance."""
        errors: list[str] = []
        warnings: list[str] = []
        validated = 0

        if "primary_phone" in data and data["primary_phone"]:
            if not E164_RE.match(str(data["primary_phone"])):
                errors.append(f"primary_phone not E.164: {data['primary_phone']}")
            validated += 1

        loc = data.get("location")
        if isinstance(loc, dict) and loc.get("country_code"):
            if not ISO_COUNTRY_RE.match(str(loc["country_code"])):
                errors.append(f"country_code not ISO Alpha-2: {loc['country_code']}")
            validated += 1

        if "skills" in data and isinstance(data["skills"], list):
            lower = [str(s).lower() for s in data["skills"]]
            if len(lower) != len(set(lower)):
                errors.append("Duplicate skills in output")
            validated += len(data["skills"])

        if "all_emails" in data and isinstance(data["all_emails"], list):
            lower = [str(e).lower() for e in data["all_emails"]]
            if len(lower) != len(set(lower)):
                errors.append("Duplicate emails in output")
            validated += len(data["all_emails"])

        if "overall_confidence" in data:
            conf = data["overall_confidence"]
            if not isinstance(conf, (int, float)) or conf < 0 or conf > 1:
                errors.append(f"Invalid overall_confidence: {conf}")
            validated += 1

        prov = data.get("provenance", [])
        if prov:
            fields_with_prov = {p.get("field") for p in prov if isinstance(p, dict)}
            for key in ("phones", "skills", "location", "years_experience", "links"):
                canonical = key
                if key == "phones" and "primary_phone" in data:
                    if not any(f in fields_with_prov for f in ("phones", "primary_phone")):
                        warnings.append(f"No provenance for {key}")
                elif key not in fields_with_prov and key.replace("_", "") in str(data.keys()):
                    warnings.append(f"Limited provenance for {key}")

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_fields=validated or len(data),
        )

    def validate_projection(self, result: ProjectionResult) -> ValidationResult:
        """Validate projected output."""
        return ValidationResult(
            valid=len(result.errors) == 0,
            errors=result.errors,
            warnings=result.warnings,
            validated_fields=result.fields_projected,
        )

    def validate_config(self, config: ProjectionConfig) -> ValidationResult:
        """Validate projection configuration."""
        errors: list[str] = []
        warnings: list[str] = []

        if not config.fields:
            warnings.append("No output fields configured")

        field_names: set[str] = set()
        for field in config.fields:
            if field.name in field_names:
                errors.append(f"Duplicate field name: {field.name}")
            field_names.add(field.name)

            if not field.from_path:
                errors.append(f"Field {field.name} missing 'from' path")

        for source, weight in config.source_weights.items():
            if weight < 0 or weight > 1:
                errors.append(f"Invalid weight for {source}: {weight}")

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_fields=len(config.fields),
        )

    def validate_against_schema(
        self,
        data: dict[str, Any],
        schema_path: Path,
    ) -> ValidationResult:
        """Validate data against a JSON Schema file."""
        if not schema_path.exists():
            return ValidationResult(
                valid=False,
                errors=[f"Schema file not found: {schema_path}"],
            )

        with schema_path.open(encoding="utf-8") as f:
            schema = json.load(f)

        validator = Draft7Validator(schema)
        validation_errors = list(validator.iter_errors(data))

        return ValidationResult(
            valid=len(validation_errors) == 0,
            errors=[f"{e.path}: {e.message}" for e in validation_errors],
            validated_fields=len(data),
        )

    def validate_output(
        self,
        data: dict[str, Any],
        *,
        required_fields: list[str] | None = None,
    ) -> ValidationResult:
        """Validate final output data."""
        errors: list[str] = []
        warnings: list[str] = []

        if required_fields:
            for field in required_fields:
                if field not in data or data[field] is None:
                    errors.append(f"Required field missing: {field}")

        if "overall_confidence" in data:
            conf = data["overall_confidence"]
            if not isinstance(conf, (int, float)) or conf < 0 or conf > 1:
                errors.append(f"Invalid overall_confidence: {conf}")

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_fields=len(data),
        )
