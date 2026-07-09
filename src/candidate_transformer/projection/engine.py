"""Configurable projection engine for runtime output shaping."""

from __future__ import annotations

from typing import Any

from candidate_transformer.exceptions import ProjectionError
from candidate_transformer.models import (
    CanonicalCandidate,
    MissingStrategy,
    ProjectionConfig,
    ProjectionFieldConfig,
    ProjectionResult,
)
from candidate_transformer.normalizers import get_default_registry
from candidate_transformer.utils import safe_get_nested


class ProjectionEngine:
    """Project canonical candidates to configurable output format."""

    def __init__(self, config: ProjectionConfig) -> None:
        self.config = config
        self.normalizer = get_default_registry()

    def project(self, candidate: CanonicalCandidate) -> ProjectionResult:
        """Project a canonical candidate to output format."""
        canonical_dict = candidate.model_dump()
        output: dict[str, Any] = {}
        warnings: list[str] = []
        errors: list[str] = []
        projected = 0
        omitted = 0
        nulled = 0

        for field_config in self.config.fields:
            try:
                result = self._project_field(canonical_dict, field_config, candidate)
                if result["action"] == "set":
                    output[field_config.name] = result["value"]
                    projected += 1
                elif result["action"] == "omit":
                    omitted += 1
                elif result["action"] == "null":
                    output[field_config.name] = None
                    nulled += 1
                    projected += 1

                if result.get("warning"):
                    warnings.append(result["warning"])
            except ProjectionError as e:
                if field_config.on_missing == MissingStrategy.ERROR:
                    errors.append(str(e))
                else:
                    warnings.append(str(e))

        if self.config.include_overall_confidence:
            output["overall_confidence"] = candidate.overall_confidence

        if self.config.include_provenance:
            output["provenance"] = self._build_provenance_output(candidate)

        return ProjectionResult(
            data=output,
            warnings=warnings,
            errors=errors,
            fields_projected=projected,
            fields_omitted=omitted,
            fields_nulled=nulled,
        )

    def _build_provenance_output(self, candidate: CanonicalCandidate) -> list[dict[str, Any]]:
        """Serialize provenance with compressed per-skill records."""
        records: list[dict[str, Any]] = []
        total_sources = len(candidate.source_records)

        for p in candidate.provenance:
            if p.field == "skills":
                continue
            records.append({
                "field": p.field,
                "value": p.value,
                "source": p.source,
                "method": p.method,
                "confidence": p.confidence,
                "chain": p.transformation_chain,
                "pipeline_chain": p.transformation_chain,
                "normalization_steps": [
                    s for s in p.transformation_chain if s.startswith("normalize:")
                ],
            })

        for skill in candidate.skills:
            conf = skill.confidence
            records.append({
                "field": "skills",
                "value": skill.canonical_name,
                "source": skill.sources[0] if skill.sources else "",
                "sources": list(skill.sources),
                "agreement_count": len(skill.sources),
                "total_sources": total_sources,
                "method": "merge_union",
                "confidence": conf.score,
                "chain": ["extraction", "normalize:skill", "merge_union"],
                "pipeline_chain": ["extraction", "normalize:skill", "merge_union"],
                "normalization_steps": ["normalize:skill"],
                "confidence_breakdown": {
                    "cross_source_agreement": conf.cross_source_agreement,
                    "validation_score": conf.validation_score,
                    "normalization_success": conf.normalization_success,
                    "reason": conf.reason,
                },
            })

        return records

    def _project_field(
        self,
        canonical: dict[str, Any],
        config: ProjectionFieldConfig,
        candidate: CanonicalCandidate,
    ) -> dict[str, Any]:
        """Project a single field."""
        value = safe_get_nested(canonical, config.from_path)

        if value is None or value == [] or value == "":
            return self._handle_missing(config)

        if config.normalize:
            norm_result = self.normalizer.normalize(config.normalize, value)
            if norm_result.success:
                value = norm_result.normalized_value
            else:
                return {
                    "action": "set",
                    "value": value,
                    "warning": f"Normalization failed for {config.name}: {norm_result.warnings}",
                }

        if config.transform:
            value = self._apply_transform(value, config.transform)

        value = self._cast_type(value, config.type)

        if config.include_confidence:
            conf = candidate.field_confidences.get(config.from_path.split(".")[0].split("[")[0])
            if conf:
                value = {"value": value, "confidence": conf.score, "reason": conf.reason}

        if config.include_provenance:
            field_name = config.from_path.split(".")[0].split("[")[0]
            prov = [p for p in candidate.provenance if p.field == field_name]
            if prov and isinstance(value, dict):
                value["provenance"] = [
                    {"source": p.source, "method": p.method} for p in prov
                ]

        return {"action": "set", "value": value}

    def _handle_missing(self, config: ProjectionFieldConfig) -> dict[str, Any]:
        """Handle missing field based on strategy."""
        strategy = config.on_missing or self.config.on_missing_default

        if strategy == MissingStrategy.OMIT:
            return {"action": "omit"}
        if strategy == MissingStrategy.NULL:
            return {"action": "null"}
        raise ProjectionError(
            f"Required field missing: {config.name}",
            path=config.from_path,
        )

    def _apply_transform(self, value: Any, transform: str) -> Any:
        """Apply named transform to value."""
        transforms: dict[str, Any] = {
            "uppercase": lambda v: str(v).upper(),
            "lowercase": lambda v: str(v).lower(),
            "first": lambda v: v[0] if isinstance(v, list) and v else v,
            "join_comma": lambda v: ", ".join(v) if isinstance(v, list) else str(v),
            "count": lambda v: len(v) if isinstance(v, list) else 1,
            "skill_names": lambda v: list(dict.fromkeys(
                s.get("canonical_name", s.get("name", s)) if isinstance(s, dict) else str(s)
                for s in (v if isinstance(v, list) else [v])
            )),
        }

        if transform in transforms:
            return transforms[transform](value)
        return value

    def _cast_type(self, value: Any, target_type: str) -> Any:
        """Cast value to target type."""
        if value is None:
            return None

        casters: dict[str, Any] = {
            "string": str,
            "integer": int,
            "float": float,
            "boolean": bool,
            "array": lambda v: v if isinstance(v, list) else [v],
            "object": lambda v: v if isinstance(v, dict) else {"value": v},
        }

        caster = casters.get(target_type)
        if caster:
            try:
                return caster(value)
            except (ValueError, TypeError):
                return value
        return value
