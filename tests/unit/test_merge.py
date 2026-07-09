"""Unit tests for merge engine."""


from candidate_transformer.mergers.engine import MergeEngine
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    SourceMetadata,
    SourceType,
)


def _make_extraction(
    source_type: SourceType,
    fields: dict[str, tuple[object, float]],
    *,
    source_id: str = "test",
    weight: float = 0.8,
) -> ExtractedCandidate:
    """Helper to create test extractions."""
    metadata = SourceMetadata(
        source_type=source_type,
        source_id=source_id,
        connector=source_type.value,
        weight=weight,
    )
    extracted_fields = {
        name: ExtractedField(name=name, value=val, confidence=conf)
        for name, (val, conf) in fields.items()
    }
    return ExtractedCandidate(source_metadata=metadata, fields=extracted_fields)


class TestMergeEngine:
    def test_merge_single_source(self) -> None:
        engine = MergeEngine()
        ext = _make_extraction(
            SourceType.ATS_JSON,
            {"full_name": ("John Doe", 0.9), "emails": (["john@test.com"], 0.9)},
        )
        result = engine.merge([ext])
        assert result.full_name == "John Doe"
        assert "john@test.com" in result.emails

    def test_merge_email_union(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(
            SourceType.ATS_JSON,
            {"emails": (["john@test.com"], 0.9)},
            source_id="ats",
        )
        ext2 = _make_extraction(
            SourceType.GITHUB_API,
            {"emails": (["john@gmail.com"], 0.8)},
            source_id="github",
        )
        result = engine.merge([ext1, ext2])
        assert len(result.emails) == 2
        assert "john@test.com" in result.emails
        assert "john@gmail.com" in result.emails

    def test_merge_name_highest_priority(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(
            SourceType.RECRUITER_NOTES,
            {"full_name": ("John D.", 0.5)},
            source_id="notes",
            weight=0.55,
        )
        ext2 = _make_extraction(
            SourceType.ATS_JSON,
            {"full_name": ("John Doe", 0.9)},
            source_id="ats",
            weight=0.95,
        )
        result = engine.merge([ext1, ext2])
        assert result.full_name == "John Doe"

    def test_merge_skills_canonicalization(self) -> None:
        engine = MergeEngine()
        ext1 = _make_extraction(
            SourceType.ATS_JSON,
            {"skills": (["Python", "JS", "React"], 0.9)},
        )
        ext2 = _make_extraction(
            SourceType.GITHUB_API,
            {"skills": (["JavaScript", "React.js"], 0.8)},
            source_id="github",
        )
        result = engine.merge([ext1, ext2])
        skill_names = [s.canonical_name for s in result.skills]
        assert "Python" in skill_names
        assert "JavaScript" in skill_names
        assert "React" in skill_names

    def test_merge_phones_e164(self) -> None:
        engine = MergeEngine()
        ext = _make_extraction(
            SourceType.ATS_JSON,
            {"phones": (["415-555-0142"], 0.9)},
        )
        result = engine.merge([ext])
        assert len(result.phones) >= 1
        assert result.phones[0].startswith("+")

    def test_merge_decisions_recorded(self) -> None:
        engine = MergeEngine()
        ext = _make_extraction(
            SourceType.ATS_JSON,
            {"full_name": ("Jane", 0.9), "emails": (["jane@test.com"], 0.9)},
        )
        engine.merge([ext])
        assert len(engine.decisions) > 0
        assert any(d.field == "full_name" for d in engine.decisions)

    def test_overall_confidence(self) -> None:
        engine = MergeEngine()
        ext = _make_extraction(
            SourceType.ATS_JSON,
            {
                "full_name": ("Test", 0.9),
                "emails": (["test@test.com"], 0.9),
                "skills": (["Python"], 0.9),
            },
        )
        result = engine.merge([ext])
        assert result.overall_confidence > 0

    def test_empty_extractions(self) -> None:
        engine = MergeEngine()
        result = engine.merge([])
        assert result.candidate_id is not None
