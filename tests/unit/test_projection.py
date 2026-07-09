"""Unit tests for projection engine."""


from candidate_transformer.models import (
    CanonicalCandidate,
    CanonicalSkill,
    Location,
    MissingStrategy,
    ProjectionConfig,
    ProjectionFieldConfig,
)
from candidate_transformer.projection.engine import ProjectionEngine
from candidate_transformer.utils import create_field_confidence


def _make_canonical() -> CanonicalCandidate:
    return CanonicalCandidate(
        candidate_id="abc123",
        full_name="Sarah Chen",
        emails=["sarah@test.com", "sarah@gmail.com"],
        phones=["+14155550142"],
        location=Location(city="San Francisco", region="CA", country_code="US"),
        headline="Senior Engineer",
        years_experience=8.0,
        skills=[
            CanonicalSkill(
                name="Python",
                canonical_name="Python",
                confidence=create_field_confidence(0.9, "test"),
                sources=["ats"],
            ),
        ],
        overall_confidence=0.85,
    )


class TestProjectionEngine:
    def test_basic_projection(self) -> None:
        config = ProjectionConfig(
            fields=[
                ProjectionFieldConfig(name="name", **{"from": "full_name"}, type="string"),
                ProjectionFieldConfig(name="email", **{"from": "emails[0]"}, type="string"),
            ],
            include_overall_confidence=False,
            include_provenance=False,
        )
        engine = ProjectionEngine(config)
        result = engine.project(_make_canonical())

        assert result.data["name"] == "Sarah Chen"
        assert result.data["email"] == "sarah@test.com"
        assert result.fields_projected == 2

    def test_missing_null_strategy(self) -> None:
        config = ProjectionConfig(
            fields=[
                ProjectionFieldConfig(
                    name="bio",
                    **{"from": "headline"},
                    type="string",
                    on_missing=MissingStrategy.NULL,
                ),
            ],
            include_overall_confidence=False,
            include_provenance=False,
        )
        candidate = CanonicalCandidate(candidate_id="test", headline=None)
        engine = ProjectionEngine(config)
        result = engine.project(candidate)
        assert result.data["bio"] is None
        assert result.fields_nulled == 1

    def test_missing_omit_strategy(self) -> None:
        config = ProjectionConfig(
            fields=[
                ProjectionFieldConfig(
                    name="bio",
                    **{"from": "headline"},
                    type="string",
                    on_missing=MissingStrategy.OMIT,
                ),
            ],
            include_overall_confidence=False,
            include_provenance=False,
        )
        candidate = CanonicalCandidate(candidate_id="test", headline=None)
        engine = ProjectionEngine(config)
        result = engine.project(candidate)
        assert "bio" not in result.data
        assert result.fields_omitted == 1

    def test_skill_transform(self) -> None:
        config = ProjectionConfig(
            fields=[
                ProjectionFieldConfig(
                    name="skills",
                    **{"from": "skills"},
                    type="array",
                    transform="skill_names",
                ),
            ],
            include_overall_confidence=False,
            include_provenance=False,
        )
        engine = ProjectionEngine(config)
        result = engine.project(_make_canonical())
        assert "Python" in result.data["skills"]

    def test_include_confidence(self) -> None:
        config = ProjectionConfig(
            fields=[],
            include_overall_confidence=True,
            include_provenance=False,
        )
        engine = ProjectionEngine(config)
        result = engine.project(_make_canonical())
        assert result.data["overall_confidence"] == 0.85

    def test_nested_path(self) -> None:
        config = ProjectionConfig(
            fields=[
                ProjectionFieldConfig(
                    name="city",
                    **{"from": "location.city"},
                    type="string",
                ),
            ],
            include_overall_confidence=False,
            include_provenance=False,
        )
        engine = ProjectionEngine(config)
        result = engine.project(_make_canonical())
        assert result.data["city"] == "San Francisco"
