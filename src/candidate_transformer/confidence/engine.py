"""Explainable confidence computation engine."""

from __future__ import annotations

from candidate_transformer.models import (
    CanonicalCandidate,
    ExtractedCandidate,
    FieldConfidence,
)
from candidate_transformer.utils import create_field_confidence


class ConfidenceEngine:
    """Compute explainable confidence scores for candidate profiles."""

    def compute_field_confidence(
        self,
        field_name: str,
        value: object,
        sources: list[ExtractedCandidate],
        *,
        source_weights: dict[str, float] | None = None,
    ) -> FieldConfidence:
        """Compute explainable confidence for a single field."""
        if value is None:
            return create_field_confidence(0.0, "Field is empty")

        weights = source_weights or {}
        contributing: list[str] = []
        source_scores: list[float] = []
        validation_score = 1.0
        normalization_success = True

        for ext in sources:
            field = ext.fields.get(field_name)
            if field and field.value:
                source_type = ext.source_metadata.source_type.value
                weight = weights.get(source_type, ext.source_metadata.weight)
                source_scores.append(field.confidence * weight)
                contributing.append(source_type)

        if not source_scores:
            return create_field_confidence(0.3, "No direct source match", sources=[])

        max_score = max(source_scores)
        cross_agreement = len(contributing) / max(len(sources), 1)
        completeness = 1.0 if value else 0.0

        final_score = (
            max_score * 0.4
            + cross_agreement * 0.25
            + validation_score * 0.2
            + completeness * 0.15
        )

        if normalization_success:
            final_score *= 1.0
        else:
            final_score *= 0.8

        reason_parts = []
        if len(contributing) > 1:
            reason_parts.append(f"Confirmed by {len(contributing)} sources")
        elif contributing:
            reason_parts.append(f"From {contributing[0]}")
        if cross_agreement > 0.5:
            reason_parts.append(f"cross-source agreement: {cross_agreement:.0%}")

        return create_field_confidence(
            final_score,
            "; ".join(reason_parts) or "Single source",
            sources=contributing,
            validation_score=validation_score,
            normalization_success=normalization_success,
            cross_source_agreement=cross_agreement,
        )

    def compute_overall_confidence(self, candidate: CanonicalCandidate) -> FieldConfidence:
        """Compute overall profile confidence with explanation."""
        field_scores: list[float] = []
        reasons: list[str] = []

        critical_fields = {
            "full_name": candidate.full_name,
            "emails": candidate.emails,
            "phones": candidate.phones,
            "skills": candidate.skills,
        }

        for fname, fval in critical_fields.items():
            if fval:
                if fname in candidate.field_confidences:
                    field_scores.append(candidate.field_confidences[fname].score)
                elif fname == "skills" and candidate.skills:
                    avg = sum(s.confidence.score for s in candidate.skills) / len(candidate.skills)
                    field_scores.append(avg)
                else:
                    field_scores.append(0.7)
                reasons.append(fname)

        if not field_scores:
            return create_field_confidence(0.0, "No fields populated")

        overall = sum(field_scores) / len(field_scores)
        source_count = len(candidate.source_records)

        return create_field_confidence(
            overall,
            f"Average of {len(field_scores)} fields from {source_count} sources: {', '.join(reasons)}",
            sources=candidate.source_records,
            cross_source_agreement=min(1.0, source_count / 3),
        )

    def explain_confidence(self, confidence: FieldConfidence) -> str:
        """Generate human-readable confidence explanation."""
        lines = [
            f"Score: {confidence.score:.2f}",
            f"Reason: {confidence.reason}",
        ]
        if confidence.contributing_sources:
            lines.append(f"Sources: {', '.join(confidence.contributing_sources)}")
        if confidence.cross_source_agreement > 0:
            lines.append(f"Cross-source agreement: {confidence.cross_source_agreement:.0%}")
        if not confidence.normalization_success:
            lines.append("Warning: Normalization had issues")
        return "\n".join(lines)
