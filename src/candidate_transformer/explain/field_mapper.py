"""Map projected output field names to canonical provenance / merge fields."""

from __future__ import annotations

from typing import Any

# projected field -> canonical field used in provenance / merge decisions
PROJECTED_TO_CANONICAL: dict[str, str] = {
    "primary_email": "emails",
    "all_emails": "emails",
    "email": "emails",
    "primary_phone": "phones",
    "phone": "phones",
    "name": "full_name",
    "id": "candidate_id",
    "skills_list": "skills",
    "linkedin": "links",
    "github": "links",
}


def resolve_canonical_field(field: str, config_fields: list[Any] | None = None) -> str:
    if field in PROJECTED_TO_CANONICAL:
        return PROJECTED_TO_CANONICAL[field]
    if config_fields:
        for fc in config_fields:
            name = fc.name if hasattr(fc, "name") else fc.get("name")
            from_path = fc.from_path if hasattr(fc, "from_path") else fc.get("from", "")
            if name == field and from_path:
                return from_path.split(".")[0].split("[")[0]
    return field.split(".")[0].split("[")[0]


def build_explain_response(
    field: str,
    result: dict[str, Any],
    merge_decisions: list[dict[str, Any]],
    *,
    config_fields: list[Any] | None = None,
    source_weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Build rich explainability payload from provenance and merge decisions."""
    canonical_field = resolve_canonical_field(field, config_fields)
    provenance = result.get("provenance", [])
    field_value = result.get(field)

    field_prov = [
        p for p in provenance
        if p.get("field") == field or p.get("field") == canonical_field
    ]

    # Scalar projection from a union/list field (e.g. primary_email from emails[0])
    if field_value is not None and field != canonical_field:
        matched = [
            p for p in field_prov
            if str(p.get("value", "")).lower() == str(field_value).lower()
        ]
        if matched:
            field_prov = matched

    decision = next(
        (d for d in merge_decisions if d.get("field") == canonical_field),
        None,
    )

    is_union = (
        decision
        and decision.get("strategy") == "union"
        and canonical_field == "skills"
        and field == "skills"
    )
    winning_source = None if is_union else (decision.get("winner_source") if decision else None)
    if not winning_source and field_prov and not is_union:
        winning_source = field_prov[0].get("source")

    alternatives: list[dict[str, Any]] = []
    if decision and decision.get("candidates_considered") and not is_union:
        for c in decision["candidates_considered"]:
            src = c.get("source", "")
            if src and src != winning_source:
                alternatives.append({
                    "source": src,
                    "value": c.get("value"),
                    "confidence": c.get("confidence"),
                })
    elif is_union and canonical_field == "skills" and decision.get("skill_details"):
        for detail in decision["skill_details"]:
            alternatives.append({
                "source": ", ".join(detail.get("contributing_sources", [])),
                "value": detail.get("canonical_name"),
                "confidence": detail.get("confidence"),
            })

    normalization_steps: list[str] = []
    pipeline_chain: list[str] = []
    reason = decision.get("reason", "") if decision else ""
    merge_strategy = decision.get("strategy", "") if decision else ""

    if field_prov:
        chain = field_prov[0].get("chain") or field_prov[0].get("pipeline_chain") or []
        pipeline_chain = list(chain)
        normalization_steps = field_prov[0].get("normalization_steps") or [
            s for s in chain if s.startswith("normalize:")
        ]
        if not reason and field_prov[0].get("method"):
            method = field_prov[0]["method"]
            src = field_prov[0].get("source", "")
            weight = (source_weights or {}).get(src, 0)
            reason = f"{method} from {src}"
            if weight:
                reason += f" (source weight {weight:.2f})"

    if decision and source_weights and winning_source and not is_union:
        winner_weight = source_weights.get(winning_source, 0)
        alt_weights = [
            (a["source"], source_weights.get(a["source"], 0))
            for a in alternatives
        ]
        if alt_weights:
            best_alt = max(alt_weights, key=lambda x: x[1])
            reason = (
                f"{winning_source} source weight {winner_weight:.2f} "
                f"exceeded {best_alt[0]} {best_alt[1]:.2f}"
            )
        elif not reason:
            reason = decision.get("reason", "")

    field_confidence = decision.get("confidence") if decision else None
    if is_union and decision and decision.get("merge_summary"):
        field_confidence = decision["merge_summary"].get("overall_skill_confidence", field_confidence)
    if field_confidence is None and field_prov:
        field_confidence = field_prov[0].get("confidence")

    return {
        "field": field,
        "canonical_field": canonical_field,
        "value": result.get(field),
        "winning_source": winning_source,
        "alternative_sources": alternatives,
        "merge_strategy": merge_strategy.replace("_", " ").title() if merge_strategy else None,
        "normalization_applied": normalization_steps,
        "pipeline_chain": pipeline_chain,
        "reason": reason,
        "field_confidence": field_confidence,
        "overall_confidence": result.get("overall_confidence"),
        "provenance": field_prov,
        "merge_summary": decision.get("merge_summary") if decision else None,
        "skill_details": decision.get("skill_details") if decision else None,
        "is_union_merge": is_union,
    }
