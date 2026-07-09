"""Configurable merge engine with explainable decisions."""

from __future__ import annotations

from typing import Any

from candidate_transformer.models import (
    CanonicalCandidate,
    CanonicalEducation,
    CanonicalExperience,
    CanonicalSkill,
    ExtractedCandidate,
    FieldConfidence,
    Location,
    MergeDecision,
    MergePolicy,
    MergePolicyField,
    MergeStrategy,
    SourceType,
)
from candidate_transformer.normalizers import get_default_registry
from candidate_transformer.normalizers.country import normalize_location_parts
from candidate_transformer.provenance.engine import ProvenanceEngine
from candidate_transformer.utils import create_field_confidence, generate_candidate_id
from candidate_transformer.mergers.skill_categories import categorize_skill
from candidate_transformer.validators.education import is_valid_education_entry

DEFAULT_SOURCE_WEIGHTS: dict[str, float] = {
    SourceType.ATS_JSON.value: 0.95,
    SourceType.RECRUITER_CSV.value: 0.90,
    SourceType.GITHUB_API.value: 0.82,
    SourceType.RESUME_PDF.value: 0.78,
    SourceType.RECRUITER_NOTES.value: 0.55,
}

DEFAULT_MERGE_POLICIES: dict[str, MergePolicyField] = {
    "full_name": MergePolicyField(strategy=MergeStrategy.HIGHEST_SOURCE_PRIORITY),
    "emails": MergePolicyField(strategy=MergeStrategy.UNION),
    "phones": MergePolicyField(strategy=MergeStrategy.HIGHEST_CONFIDENCE),
    "headline": MergePolicyField(strategy=MergeStrategy.HIGHEST_SOURCE_PRIORITY),
    "skills": MergePolicyField(strategy=MergeStrategy.UNION),
    "experience": MergePolicyField(strategy=MergeStrategy.MERGE_TIMELINE),
    "education": MergePolicyField(strategy=MergeStrategy.MERGE_INSTITUTIONS),
    "location": MergePolicyField(strategy=MergeStrategy.HIGHEST_CONFIDENCE),
    "links": MergePolicyField(strategy=MergeStrategy.UNION),
    "years_experience": MergePolicyField(strategy=MergeStrategy.HIGHEST_CONFIDENCE),
    "current_company": MergePolicyField(strategy=MergeStrategy.HIGHEST_SOURCE_PRIORITY),
    "title": MergePolicyField(strategy=MergeStrategy.HIGHEST_SOURCE_PRIORITY),
}


class MergeEngine:
    """Merge multiple extracted candidates into a canonical profile."""

    def __init__(
        self,
        policy: MergePolicy | None = None,
        provenance_engine: ProvenanceEngine | None = None,
    ) -> None:
        self.policy = policy or self._default_policy()
        self.normalizer = get_default_registry()
        self.provenance = provenance_engine or ProvenanceEngine()
        self.decisions: list[MergeDecision] = []

    def _default_policy(self) -> MergePolicy:
        return MergePolicy(
            fields=DEFAULT_MERGE_POLICIES,
            source_weights=DEFAULT_SOURCE_WEIGHTS,
        )

    def merge(
        self,
        extractions: list[ExtractedCandidate],
        *,
        candidate_id: str | None = None,
    ) -> CanonicalCandidate:
        """Merge all extracted candidates into one canonical profile."""
        self.decisions = []

        if not extractions:
            cid = candidate_id or generate_candidate_id("empty")
            return CanonicalCandidate(candidate_id=cid)

        identifiers = self._collect_identifiers(extractions)
        cid = candidate_id or generate_candidate_id(*identifiers)

        candidate = CanonicalCandidate(
            candidate_id=cid,
            source_records=[e.source_metadata.source_id for e in extractions],
        )

        candidate.full_name = self._merge_scalar(extractions, "full_name", "name")
        candidate.emails = self._merge_list(extractions, "emails", "email")
        candidate.phones = self._merge_phones(extractions)
        candidate.headline = self._merge_scalar(extractions, "headline", "bio", "summary")
        candidate.skills = self._merge_skills(extractions)
        candidate.experience = self._merge_experience(extractions)
        candidate.education = self._merge_education(extractions)
        candidate.location = self._merge_location(extractions)
        candidate.links = self._merge_links(extractions)
        candidate.years_experience = self._merge_years(extractions)
        candidate.provenance = self.provenance.get_all_records()
        candidate.field_confidences = self._compute_field_confidences(candidate)
        candidate.overall_confidence = self._compute_overall_confidence(candidate)

        return candidate

    def _collect_identifiers(self, extractions: list[ExtractedCandidate]) -> list[str]:
        ids: list[str] = []
        for ext in extractions:
            for field_name in ("emails", "full_name", "github"):
                field = ext.fields.get(field_name)
                if field:
                    val = field.value
                    if isinstance(val, list):
                        ids.extend(str(v) for v in val)
                    else:
                        ids.append(str(val))
        return ids

    def _get_policy(self, field: str) -> MergePolicyField:
        return self.policy.fields.get(field, MergePolicyField(strategy=self.policy.default_strategy))

    def _source_weight(self, extraction: ExtractedCandidate) -> float:
        source_type = extraction.source_metadata.source_type.value
        return self.policy.source_weights.get(
            source_type,
            extraction.source_metadata.weight,
        )

    def _record_provenance(
        self,
        field: str,
        value: Any,
        source: str,
        method: str,
        confidence: float,
        *,
        norm_steps: list[str] | None = None,
    ) -> None:
        chain = ["extraction"]
        if norm_steps:
            chain.extend(norm_steps)
        chain.append(method)
        self.provenance.record(
            field=field,
            value=value,
            source=source,
            connector=source,
            method=method,
            confidence=confidence,
            chain=chain,
        )

    def _normalize_date_field(self, value: Any) -> tuple[str | None, bool]:
        if value is None or (isinstance(value, str) and not str(value).strip()):
            return None, False
        norm = self.normalizer.normalize("end_date", value)
        if norm.metadata.get("is_current"):
            return None, True
        if norm.success and norm.normalized_value:
            val = str(norm.normalized_value)
            if len(val) == 4:
                return val, False
            return val[:7] if len(val) >= 7 else val, False
        return None, False

    def _merge_scalar(
        self,
        extractions: list[ExtractedCandidate],
        *field_names: str,
    ) -> str | None:
        """Merge scalar field using highest source priority."""
        candidates: list[dict[str, Any]] = []

        for ext in extractions:
            for fname in field_names:
                field = ext.fields.get(fname)
                if field and field.value:
                    weight = self._source_weight(ext)
                    norm = self.normalizer.normalize("name" if "name" in fname else fname, field.value)
                    norm_steps: list[str] = []
                    if norm.normalizer and norm.normalizer != "passthrough":
                        norm_steps.append(f"normalize:{norm.normalizer}")
                    candidates.append({
                        "value": norm.normalized_value or field.value,
                        "source": ext.source_metadata.source_type.value,
                        "confidence": field.confidence * weight,
                        "weight": weight,
                        "norm_steps": norm_steps,
                    })
                    break

        if not candidates:
            return None

        winner = max(candidates, key=lambda c: (c["weight"], c["confidence"]))
        field_name = field_names[0]

        self.decisions.append(MergeDecision(
            field=field_name,
            strategy=MergeStrategy.HIGHEST_SOURCE_PRIORITY,
            winner_source=winner["source"],
            winner_value=winner["value"],
            candidates_considered=candidates,
            reason=f"Highest source priority: {winner['source']} (weight={winner['weight']:.2f})",
            confidence=winner["confidence"],
        ))

        self._record_provenance(
            field_name,
            winner["value"],
            winner["source"],
            "merge_highest_priority",
            winner["confidence"],
            norm_steps=winner.get("norm_steps"),
        )

        return str(winner["value"])

    def _merge_list(
        self,
        extractions: list[ExtractedCandidate],
        *field_names: str,
    ) -> list[str]:
        """Merge list fields using union strategy."""
        seen: dict[str, dict[str, Any]] = {}
        candidates: list[dict[str, Any]] = []

        for ext in extractions:
            for fname in field_names:
                field = ext.fields.get(fname)
                if not field:
                    continue

                values = field.value if isinstance(field.value, list) else [field.value]
                weight = self._source_weight(ext)

                for val in values:
                    if not val:
                        continue
                    norm_type = "email" if "email" in fname else fname
                    norm = self.normalizer.normalize(norm_type, val)
                    normalized = str(norm.normalized_value or val).lower()

                    entry = {
                        "value": norm.normalized_value or val,
                        "source": ext.source_metadata.source_type.value,
                        "confidence": field.confidence * weight,
                    }
                    candidates.append(entry)

                    if normalized not in seen or entry["confidence"] > seen[normalized]["confidence"]:
                        seen[normalized] = entry

        field_name = field_names[0]
        result = sorted(seen.values(), key=lambda x: x["confidence"], reverse=True)
        values = [str(r["value"]) for r in result]

        self.decisions.append(MergeDecision(
            field=field_name,
            strategy=MergeStrategy.UNION,
            winner_value=values,
            candidates_considered=candidates,
            reason=f"Union of {len(values)} unique values from {len(extractions)} sources",
            confidence=max((r["confidence"] for r in result), default=0.0),
        ))

        for r in result:
            self._record_provenance(
                field_name,
                r["value"],
                r["source"],
                "merge_union",
                r["confidence"],
                norm_steps=["normalize:email"] if "email" in field_name else None,
            )

        return values

    def _merge_phones(self, extractions: list[ExtractedCandidate]) -> list[str]:
        """Merge phone numbers with E.164 normalization."""
        seen: dict[str, dict[str, Any]] = {}

        for ext in extractions:
            field = ext.fields.get("phones")
            if not field:
                continue

            values = field.value if isinstance(field.value, list) else [field.value]
            weight = self._source_weight(ext)

            for val in values:
                if not val:
                    continue
                norm = self.normalizer.normalize("phone", val)
                if norm.success and norm.normalized_value:
                    key = str(norm.normalized_value)
                    entry = {
                        "value": norm.normalized_value,
                        "source": ext.source_metadata.source_type.value,
                        "confidence": field.confidence * weight,
                    }
                    if key not in seen or entry["confidence"] > seen[key]["confidence"]:
                        seen[key] = entry

        result = sorted(seen.values(), key=lambda x: x["confidence"], reverse=True)
        values = [str(r["value"]) for r in result]

        if values:
            self.decisions.append(MergeDecision(
                field="phones",
                strategy=MergeStrategy.HIGHEST_CONFIDENCE,
                winner_value=values[0] if len(values) == 1 else values,
                candidates_considered=list(seen.values()),
                reason="Highest confidence E.164 normalized phones",
                confidence=result[0]["confidence"] if result else 0.0,
            ))
            for r in result:
                self._record_provenance(
                    "phones",
                    r["value"],
                    r["source"],
                    "merge_highest_confidence",
                    r["confidence"],
                    norm_steps=["normalize:phone"],
                )

        return values

    def _merge_skills(self, extractions: list[ExtractedCandidate]) -> list[CanonicalSkill]:
        """Merge skills with canonicalization and source tracking."""
        skill_map: dict[str, CanonicalSkill] = {}
        incoming: list[dict[str, Any]] = []
        normalization_history: dict[str, list[str]] = {}
        total_extracted = 0
        aliases_normalized = 0
        duplicates_removed = 0
        filtered_count = 0
        total_sources = len(extractions)

        for ext in extractions:
            field = ext.fields.get("skills")
            if not field:
                continue

            values = field.value if isinstance(field.value, list) else [field.value]
            weight = self._source_weight(ext)
            source = ext.source_metadata.source_type.value

            for val in values:
                if not val:
                    continue
                total_extracted += 1
                raw = str(val).strip()
                norm = self.normalizer.normalize("skill", val)
                if not norm.success or not norm.normalized_value:
                    filtered_count += 1
                    incoming.append({
                        "value": raw,
                        "source": source,
                        "status": "filtered",
                        "confidence": field.confidence * weight,
                        "reason": "Failed validation or noise skill",
                    })
                    continue

                canonical = str(norm.normalized_value)
                is_alias = raw.lower() != canonical.lower()
                if is_alias:
                    history = normalization_history.setdefault(canonical, [])
                    step = f"{raw} → {canonical}"
                    if step not in history:
                        history.append(step)

                if canonical in skill_map:
                    duplicates_removed += 1
                    existing = skill_map[canonical]
                    if source not in existing.sources:
                        existing.sources.append(source)
                    existing.confidence = create_field_confidence(
                        max(existing.confidence.score, field.confidence * weight),
                        f"Confirmed by {len(existing.sources)} sources",
                        sources=existing.sources,
                        cross_source_agreement=len(existing.sources) / max(total_sources, 1),
                    )
                    incoming.append({
                        "value": raw,
                        "canonical_name": canonical,
                        "source": source,
                        "status": "duplicate",
                        "confidence": field.confidence * weight,
                        "reason": f"Merged into canonical '{canonical}'",
                    })
                else:
                    if is_alias:
                        aliases_normalized += 1
                    skill_map[canonical] = CanonicalSkill(
                        name=raw,
                        canonical_name=canonical,
                        confidence=create_field_confidence(
                            field.confidence * weight,
                            f"From {source}",
                            sources=[source],
                            cross_source_agreement=1 / max(total_sources, 1),
                        ),
                        sources=[source],
                    )
                    incoming.append({
                        "value": raw,
                        "canonical_name": canonical,
                        "source": source,
                        "status": "included",
                        "confidence": field.confidence * weight,
                        "reason": "Included in union merge",
                    })

        skills = sorted(skill_map.values(), key=lambda s: s.confidence.score, reverse=True)
        confidences = [s.confidence.score for s in skills]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        skill_details: list[dict[str, Any]] = []
        for skill in skills:
            conf = skill.confidence
            agreement = len(skill.sources)
            low_confidence = agreement <= 1 or conf.score < 0.60
            low_reason = None
            if low_confidence:
                if agreement <= 1 and skill.sources:
                    low_reason = f"Only extracted from {skill.sources[0]}."
                else:
                    low_reason = conf.reason or "Confidence below threshold."

            skill_details.append({
                "canonical_name": skill.canonical_name,
                "contributing_sources": list(skill.sources),
                "agreement_count": agreement,
                "total_sources": total_sources,
                "confidence": conf.score,
                "confidence_breakdown": {
                    "cross_source_agreement": conf.cross_source_agreement,
                    "validation_score": conf.validation_score,
                    "normalization_success": conf.normalization_success,
                    "reason": conf.reason,
                },
                "normalization_history": normalization_history.get(skill.canonical_name, []),
                "category": categorize_skill(skill.canonical_name),
                "low_confidence": low_confidence,
                "low_confidence_reason": low_reason,
            })

        merge_summary = {
            "extracted": total_extracted,
            "aliases_normalized": aliases_normalized,
            "duplicates_removed": duplicates_removed,
            "filtered": filtered_count,
            "canonical_retained": len(skills),
            "unique_sources": total_sources,
            "average_confidence": avg_confidence,
            "highest_confidence": max(confidences) if confidences else 0.0,
            "lowest_confidence": min(confidences) if confidences else 0.0,
            "overall_skill_confidence": avg_confidence,
        }
        merged_result = {
            "canonical_skills": len(skills),
            "unique_skills": len(skills),
            "duplicates_removed": duplicates_removed,
            "label": f"{len(skills)} Canonical Skills",
        }

        self.decisions.append(MergeDecision(
            field="skills",
            strategy=MergeStrategy.UNION,
            winner_value=[s.canonical_name for s in skills],
            candidates_considered=incoming,
            reason=(
                f"{total_extracted} extracted, {aliases_normalized} aliases normalized, "
                f"{duplicates_removed} duplicates removed, {len(skills)} canonical skills retained"
            ),
            confidence=avg_confidence,
            merge_summary=merge_summary,
            merged_result=merged_result,
            skill_details=skill_details,
        ))

        for skill in skills:
            self._record_provenance(
                "skills",
                skill.canonical_name,
                skill.sources[0] if skill.sources else "",
                "merge_union",
                skill.confidence.score,
                norm_steps=["normalize:skill"],
            )

        return skills

    def _merge_experience(self, extractions: list[ExtractedCandidate]) -> list[CanonicalExperience]:
        """Merge experience entries by timeline."""
        all_exp: list[CanonicalExperience] = []
        seen: set[str] = set()

        for ext in extractions:
            field = ext.fields.get("experience")
            if not field:
                continue

            entries = field.value if isinstance(field.value, list) else [field.value]
            weight = self._source_weight(ext)
            source = ext.source_metadata.source_type.value

            for entry in entries:
                if isinstance(entry, dict):
                    company = str(entry.get("company", ""))
                    title = str(entry.get("title", ""))
                    key = f"{company}|{title}".lower()

                    if key in seen:
                        continue
                    seen.add(key)

                    start_date, _ = self._normalize_date_field(entry.get("start_date"))
                    end_raw = entry.get("end_date")
                    end_date, is_current = self._normalize_date_field(end_raw)
                    if not is_current and isinstance(end_raw, str) and end_raw.lower() in ("present", "current"):
                        is_current = True
                        end_date = None

                    all_exp.append(CanonicalExperience(
                        company=company,
                        title=title,
                        start_date=start_date,
                        end_date=end_date,
                        is_current=is_current,
                        description=entry.get("description"),
                        confidence=create_field_confidence(
                            field.confidence * weight,
                            f"From {source}",
                            sources=[source],
                        ),
                        sources=[source],
                    ))
                    self._record_provenance(
                        "experience",
                        f"{title} @ {company}",
                        source,
                        "merge_timeline",
                        field.confidence * weight,
                        norm_steps=["normalize:date"] if start_date or end_date or is_current else None,
                    )

        return sorted(all_exp, key=lambda e: e.start_date or "", reverse=True)

    def _merge_education(self, extractions: list[ExtractedCandidate]) -> list[CanonicalEducation]:
        """Merge education entries by institution."""
        edu_map: dict[str, CanonicalEducation] = {}

        for ext in extractions:
            field = ext.fields.get("education")
            if not field:
                continue

            entries = field.value if isinstance(field.value, list) else [field.value]
            weight = self._source_weight(ext)
            source = ext.source_metadata.source_type.value

            for entry in entries:
                if isinstance(entry, dict):
                    if not is_valid_education_entry(entry, source_confidence=field.confidence * weight):
                        continue
                    institution = str(entry.get("institution", "")).strip()
                    key = institution.lower()

                    if key not in edu_map:
                        edu_map[key] = CanonicalEducation(
                            institution=institution,
                            degree=entry.get("degree"),
                            field_of_study=entry.get("field_of_study"),
                            start_date=entry.get("start_date"),
                            end_date=entry.get("end_date"),
                            confidence=create_field_confidence(
                                field.confidence * weight,
                                f"From {source}",
                                sources=[source],
                            ),
                            sources=[source],
                        )
                        self._record_provenance(
                            "education",
                            f"{entry.get('degree', '')} @ {institution}",
                            source,
                            "merge_institutions",
                            field.confidence * weight,
                        )
                    elif source not in edu_map[key].sources:
                        edu_map[key].sources.append(source)

        return list(edu_map.values())

    def _merge_location(self, extractions: list[ExtractedCandidate]) -> Location | None:
        """Merge location from highest confidence source with ISO country normalization."""
        best: tuple[float, Location, str] | None = None

        for ext in extractions:
            field = ext.fields.get("location")
            if not field or not field.value:
                continue

            weight = self._source_weight(ext)
            confidence = field.confidence * weight
            raw = str(field.value)
            location = normalize_location_parts(raw, normalizer_registry=self.normalizer)
            source = ext.source_metadata.source_type.value

            if best is None or confidence > best[0]:
                best = (confidence, location, source)

        if best:
            _, location, source = best
            self.decisions.append(MergeDecision(
                field="location",
                strategy=MergeStrategy.HIGHEST_CONFIDENCE,
                winner_source=source,
                winner_value=location.model_dump(),
                reason=f"Highest confidence location from {source}",
                confidence=best[0],
            ))
            self._record_provenance(
                "location",
                location.raw or location.city,
                source,
                "merge_highest_confidence",
                best[0],
                norm_steps=["normalize:country", "normalize:state"],
            )
            return location

        return None

    def _normalize_github_url(self, value: Any) -> tuple[str | None, str | None]:
        """Return (profile_url, username) for a GitHub value."""
        norm = self.normalizer.normalize("github", value)
        if norm.success and norm.metadata.get("profile_url"):
            return str(norm.metadata["profile_url"]), str(norm.metadata.get("username", ""))
        return None, None

    def _merge_links(self, extractions: list[ExtractedCandidate]) -> dict[str, str]:
        """Merge links using union with URL normalization and deduplication."""
        links: dict[str, str] = {}
        candidates: list[dict[str, Any]] = []
        github_by_username: dict[str, str] = {}

        for ext in extractions:
            source = ext.source_metadata.source_type.value
            for field_name in ("links", "linkedin", "github", "portfolio"):
                field = ext.fields.get(field_name)
                if not field:
                    continue

                if isinstance(field.value, dict):
                    for k, v in field.value.items():
                        key = str(k).lower()
                        raw = str(v).strip()
                        if key == "github":
                            url, username = self._normalize_github_url(raw)
                            if url and username:
                                if username in github_by_username:
                                    candidates.append({
                                        "value": raw,
                                        "source": source,
                                        "key": key,
                                        "status": "duplicate",
                                        "normalized": github_by_username[username],
                                        "reason": f"Same GitHub user as {github_by_username[username]}",
                                    })
                                else:
                                    github_by_username[username] = url
                                    links[key] = url
                                    candidates.append({
                                        "value": raw,
                                        "source": source,
                                        "key": key,
                                        "status": "included",
                                        "normalized": url,
                                    })
                            continue
                        norm = self.normalizer.normalize(key, raw) if key in ("linkedin", "portfolio") else None
                        normalized = str(norm.normalized_value) if norm and norm.success else raw
                        links[key] = normalized
                        candidates.append({
                            "value": raw,
                            "source": source,
                            "key": key,
                            "status": "included",
                            "normalized": normalized,
                        })
                elif field_name in ("linkedin", "github", "portfolio"):
                    raw = str(field.value).strip()
                    if field_name == "github":
                        url, username = self._normalize_github_url(raw)
                        if url and username:
                            if username in github_by_username:
                                candidates.append({
                                    "value": raw,
                                    "source": source,
                                    "key": field_name,
                                    "status": "duplicate",
                                    "normalized": github_by_username[username],
                                    "reason": f"Same GitHub user as {github_by_username[username]}",
                                })
                            else:
                                github_by_username[username] = url
                                links[field_name] = url
                                candidates.append({
                                    "value": raw,
                                    "source": source,
                                    "key": field_name,
                                    "status": "included",
                                    "normalized": url,
                                })
                        continue
                    norm = self.normalizer.normalize(field_name, field.value)
                    if norm.success and norm.normalized_value:
                        links[field_name] = str(norm.normalized_value)
                        candidates.append({
                            "value": raw,
                            "source": source,
                            "key": field_name,
                            "status": "included",
                            "normalized": str(norm.normalized_value),
                        })

        if links:
            duplicates = sum(1 for c in candidates if c.get("status") == "duplicate")
            self.decisions.append(MergeDecision(
                field="links",
                strategy=MergeStrategy.UNION,
                winner_value=links,
                candidates_considered=candidates,
                reason=f"Union of {len(links)} link(s)",
                confidence=0.85,
                merged_result={
                    "canonical_links": len(links),
                    "duplicates_removed": duplicates,
                    "label": f"{len(links)} Canonical Links",
                },
            ))
            seen_link_values: set[str] = set()
            for c in candidates:
                if c.get("status") == "duplicate":
                    continue
                normalized = c.get("normalized", c["value"])
                if normalized in seen_link_values:
                    continue
                seen_link_values.add(str(normalized))
                self._record_provenance(
                    "links",
                    normalized,
                    c["source"],
                    "merge_union",
                    0.85,
                    norm_steps=[f"normalize:{c['key']}"] if c.get("key") in ("linkedin", "github") else None,
                )

        return links

    def _merge_years(self, extractions: list[ExtractedCandidate]) -> float | None:
        """Merge years of experience from highest confidence source."""
        best: tuple[float, float, str] | None = None

        for ext in extractions:
            for fname in ("years_experience", "yearsOfExperience", "totalExperience"):
                field = ext.fields.get(fname)
                if not field:
                    continue
                try:
                    years = float(field.value)
                    weight = self._source_weight(ext)
                    confidence = field.confidence * weight
                    source = ext.source_metadata.source_type.value
                    if best is None or confidence > best[0]:
                        best = (confidence, years, source)
                except (ValueError, TypeError):
                    continue

        if best:
            confidence, years, source = best
            self.decisions.append(MergeDecision(
                field="years_experience",
                strategy=MergeStrategy.HIGHEST_CONFIDENCE,
                winner_source=source,
                winner_value=years,
                reason=f"Highest confidence years from {source}",
                confidence=confidence,
            ))
            self._record_provenance(
                "years_experience",
                years,
                source,
                "merge_highest_confidence",
                confidence,
            )
            return years

        return None

    def _compute_field_confidences(self, candidate: CanonicalCandidate) -> dict[str, FieldConfidence]:
        confidences: dict[str, FieldConfidence] = {}

        if candidate.full_name:
            confidences["full_name"] = create_field_confidence(
                0.8, "Merged from multiple sources",
                sources=candidate.source_records,
            )
        if candidate.emails:
            confidences["emails"] = create_field_confidence(
                0.9, f"{len(candidate.emails)} email(s) verified",
                sources=candidate.source_records,
            )
        if candidate.phones:
            confidences["phones"] = create_field_confidence(
                0.85, "E.164 normalized",
                sources=candidate.source_records,
            )
        if candidate.skills:
            avg = sum(s.confidence.score for s in candidate.skills) / len(candidate.skills)
            confidences["skills"] = create_field_confidence(
                avg, f"{len(candidate.skills)} skills from {len(candidate.source_records)} sources",
                cross_source_agreement=avg,
            )

        return confidences

    def _compute_overall_confidence(self, candidate: CanonicalCandidate) -> float:
        scores: list[float] = []

        for conf in candidate.field_confidences.values():
            scores.append(conf.score)

        for skill in candidate.skills:
            scores.append(skill.confidence.score)

        if not scores:
            return 0.0

        return round(sum(scores) / len(scores), 3)
