"""Tests for skills union merge visualization semantics and metadata."""

from candidate_transformer.mergers.engine import MergeEngine
from candidate_transformer.mergers.skill_categories import categorize_skill
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    SourceMetadata,
    SourceType,
)
from candidate_transformer.projection.engine import ProjectionEngine
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig


def _make_extraction(
    source_type: SourceType,
    skills: list[str],
    *,
    source_id: str | None = None,
    confidence: float = 0.9,
) -> ExtractedCandidate:
    return ExtractedCandidate(
        source_metadata=SourceMetadata(
            source_type=source_type,
            source_id=source_id or source_type.value,
            connector=source_type.value,
            weight=0.9,
        ),
        fields={
            "skills": ExtractedField(name="skills", value=skills, confidence=confidence),
        },
    )


class TestUnionMergeSemantics:
    def test_incoming_candidates_use_union_status_not_winner(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(SourceType.ATS_JSON, ["Python", "JS"])
        ext2 = _make_extraction(SourceType.GITHUB_API, ["JavaScript", "React"], source_id="github")
        engine.merge([ext1, ext2])

        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        assert skills_decision.strategy.value == "union"
        assert skills_decision.winner_source is None

        statuses = {c.get("status") for c in skills_decision.candidates_considered}
        assert "included" in statuses
        assert "duplicate" in statuses
        assert "winner" not in statuses
        assert "loser" not in statuses

    def test_merge_summary_counts(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(SourceType.ATS_JSON, ["Python", "AWS", "api"])
        ext2 = _make_extraction(SourceType.GITHUB_API, ["Python", "Amazon Web Services"], source_id="github")
        result = engine.merge([ext1, ext2])

        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        summary = skills_decision.merge_summary
        assert summary is not None
        assert summary["extracted"] >= 4
        assert summary["duplicates_removed"] >= 1
        assert summary["canonical_retained"] == len(result.skills)
        assert summary["overall_skill_confidence"] > 0

    def test_merged_result_label(self) -> None:
        engine = MergeEngine()
        engine.merge([_make_extraction(SourceType.ATS_JSON, ["Python", "Go"])])
        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        assert skills_decision.merged_result is not None
        assert "Canonical Skills" in skills_decision.merged_result["label"]


class TestPerSkillProvenance:
    def test_skill_details_include_sources_and_agreement(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(SourceType.ATS_JSON, ["Python"])
        ext2 = _make_extraction(SourceType.GITHUB_API, ["Python"], source_id="github")
        ext3 = _make_extraction(SourceType.RECRUITER_CSV, ["Python"], source_id="csv")
        engine.merge([ext1, ext2, ext3])

        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        python = next(s for s in skills_decision.skill_details if s["canonical_name"] == "Python")
        assert python["agreement_count"] == 3
        assert len(python["contributing_sources"]) == 3
        assert python["confidence"] > 0

    def test_provenance_compressed_one_record_per_skill(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(SourceType.ATS_JSON, ["Python"])
        ext2 = _make_extraction(SourceType.GITHUB_API, ["Python"], source_id="github")
        result = engine.merge([ext1, ext2])

        config = ProjectionConfig(
            version="1.0",
            fields=[ProjectionFieldConfig(name="skills", **{"from": "skills"})],
            include_provenance=True,
        )
        projected = ProjectionEngine(config).project(result)
        skill_prov = [p for p in projected.data["provenance"] if p["field"] == "skills"]
        python_prov = [p for p in skill_prov if p["value"] == "Python"]
        assert len(python_prov) == 1
        assert python_prov[0]["agreement_count"] == 2
        assert len(python_prov[0]["sources"]) == 2


class TestSkillCategories:
    def test_categorize_python(self) -> None:
        assert categorize_skill("Python") == "Languages"

    def test_categorize_aws(self) -> None:
        assert categorize_skill("Amazon Web Services") == "Cloud"

    def test_categorize_unknown(self) -> None:
        assert categorize_skill("ObscureTool") == "Other"

    def test_skill_details_include_category(self) -> None:
        engine = MergeEngine()
        engine.merge([_make_extraction(SourceType.ATS_JSON, ["Python", "Docker"])])
        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        categories = {s["category"] for s in skills_decision.skill_details}
        assert "Languages" in categories
        assert "DevOps" in categories


class TestLinkNormalization:
    def test_github_username_becomes_url(self) -> None:
        engine = MergeEngine()
        ext = ExtractedCandidate(
            source_metadata=SourceMetadata(
                source_type=SourceType.GITHUB_API,
                source_id="gh",
                connector="github_api",
            ),
            fields={
                "github": ExtractedField(name="github", value="schen-dev", confidence=0.9),
            },
        )
        result = engine.merge([ext])
        assert result.links["github"] == "https://github.com/schen-dev"

    def test_duplicate_github_username_and_url_deduped(self) -> None:
        engine = MergeEngine()
        ext1 = ExtractedCandidate(
            source_metadata=SourceMetadata(
                source_type=SourceType.GITHUB_API,
                source_id="gh",
                connector="github_api",
            ),
            fields={
                "github": ExtractedField(name="github", value="schen-dev", confidence=0.9),
            },
        )
        ext2 = ExtractedCandidate(
            source_metadata=SourceMetadata(
                source_type=SourceType.ATS_JSON,
                source_id="ats",
                connector="ats_json",
            ),
            fields={
                "links": ExtractedField(
                    name="links",
                    value={"github": "https://github.com/schen-dev"},
                    confidence=0.9,
                ),
            },
        )
        result = engine.merge([ext1, ext2])
        assert result.links["github"] == "https://github.com/schen-dev"
        links_decision = next(d for d in engine.decisions if d.field == "links")
        dupes = [c for c in links_decision.candidates_considered if c.get("status") == "duplicate"]
        assert len(dupes) >= 1


class TestLowConfidenceSkills:
    def test_single_source_skill_flagged_low_confidence(self) -> None:
        engine = MergeEngine()
        engine.merge([_make_extraction(SourceType.GITHUB_API, ["ObscureToolXYZ"])])
        skills_decision = next(d for d in engine.decisions if d.field == "skills")
        skill = skills_decision.skill_details[0]
        assert skill["agreement_count"] == 1
        assert skill["low_confidence"] is True
        assert skill["low_confidence_reason"] is not None
