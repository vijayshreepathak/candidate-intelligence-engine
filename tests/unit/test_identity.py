"""Unit tests for identity resolution."""


from candidate_transformer.identity.resolver import IdentityResolutionEngine
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    SourceMetadata,
    SourceType,
)


def _make_candidate(
    source_id: str,
    email: str | None = None,
    name: str | None = None,
    github: str | None = None,
    phone: str | None = None,
) -> ExtractedCandidate:
    fields: dict[str, ExtractedField] = {}
    if email:
        fields["emails"] = ExtractedField(name="emails", value=[email], confidence=0.9)
    if name:
        fields["full_name"] = ExtractedField(name="full_name", value=name, confidence=0.9)
    if github:
        fields["github"] = ExtractedField(name="github", value=github, confidence=0.9)
    if phone:
        fields["phones"] = ExtractedField(name="phones", value=[phone], confidence=0.9)

    return ExtractedCandidate(
        source_metadata=SourceMetadata(
            source_type=SourceType.ATS_JSON,
            source_id=source_id,
            connector="test",
        ),
        fields=fields,
    )


class TestIdentityResolution:
    def test_email_match(self) -> None:
        engine = IdentityResolutionEngine()
        a = _make_candidate("ats", email="john@test.com", name="John Doe")
        b = _make_candidate("github", email="john@test.com", name="John D.")

        match = engine._compute_match(a, b)
        assert match.match_score >= 0.5
        assert "email" in match.matched_fields

    def test_github_match(self) -> None:
        engine = IdentityResolutionEngine()
        a = _make_candidate("ats", github="johndoe")
        b = _make_candidate("github", github="johndoe")

        match = engine._compute_match(a, b)
        assert match.match_score >= 0.5
        assert "github" in match.matched_fields

    def test_no_match(self) -> None:
        engine = IdentityResolutionEngine()
        a = _make_candidate("ats", email="a@test.com", name="Alice")
        b = _make_candidate("github", email="b@test.com", name="Bob")

        match = engine._compute_match(a, b)
        assert match.match_score < 0.5

    def test_resolve_groups(self) -> None:
        engine = IdentityResolutionEngine()
        c1 = _make_candidate("ats", email="sarah@test.com", name="Sarah Chen")
        c2 = _make_candidate("github", email="sarah@test.com", name="Sarah Chen")
        c3 = _make_candidate("notes", email="other@test.com", name="Other Person")

        groups = engine.resolve([[c1], [c2], [c3]])
        assert len(groups) == 2

    def test_name_similarity_match(self) -> None:
        engine = IdentityResolutionEngine()
        a = _make_candidate("ats", name="Sarah Chen")
        b = _make_candidate("resume", name="Sarah Chen")

        match = engine._compute_match(a, b)
        assert match.match_score > 0
        assert "name" in match.matched_fields
