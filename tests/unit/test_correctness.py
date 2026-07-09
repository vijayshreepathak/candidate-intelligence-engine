"""Tests for correctness fixes: country, education, skills, dates, provenance."""

from pathlib import Path

from candidate_transformer.core.pipeline import TransformationPipeline
from candidate_transformer.mergers.engine import MergeEngine
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from candidate_transformer.normalizers.country import CountryNormalizer, normalize_location_parts
from candidate_transformer.normalizers.skill import SkillNormalizer
from candidate_transformer.utils import load_json_file
from candidate_transformer.validators.education import is_valid_education_entry, is_valid_institution

EXAMPLES = Path(__file__).parent.parent.parent / "examples"
INPUTS = EXAMPLES / "sample_inputs"


class TestCountryNormalization:
    def test_united_states_to_us(self) -> None:
        n = CountryNormalizer()
        assert n.normalize("United States").normalized_value == "US"

    def test_usa_alias(self) -> None:
        n = CountryNormalizer()
        assert n.normalize("USA").normalized_value == "US"

    def test_america_alias(self) -> None:
        n = CountryNormalizer()
        assert n.normalize("America").normalized_value == "US"

    def test_india_to_in(self) -> None:
        n = CountryNormalizer()
        assert n.normalize("India").normalized_value == "IN"

    def test_location_parts_iso(self) -> None:
        loc = normalize_location_parts("San Francisco, California, United States")
        assert loc.city == "San Francisco"
        assert loc.region == "CA"
        assert loc.country_code == "US"
        assert loc.raw == "San Francisco, California, United States"


class TestEducationValidation:
    def test_rejects_unknown_institution(self) -> None:
        assert not is_valid_institution("Unknown")

    def test_rejects_postgresql_in_institution(self) -> None:
        assert not is_valid_institution("o and PostgreSQL EDUCATION Stanford University")

    def test_accepts_stanford(self) -> None:
        assert is_valid_institution("Stanford University")

    def test_rejects_invalid_entry(self) -> None:
        assert not is_valid_education_entry({"institution": "Unknown", "degree": "B.S."})


class TestSkillCanonicalization:
    def test_aws_maps_to_amazon_web_services(self) -> None:
        n = SkillNormalizer()
        assert n.normalize("AWS").normalized_value == "Amazon Web Services"

    def test_api_maps_to_rest_api(self) -> None:
        n = SkillNormalizer()
        assert n.normalize("api").normalized_value == "REST API"

    def test_rejects_dashboard_noise(self) -> None:
        n = SkillNormalizer()
        assert not n.normalize("Dashboard").success

    def test_dedup_canonical_via_registry(self) -> None:
        n = SkillNormalizer()
        assert n.normalize("REST API").normalized_value == n.normalize("REST").normalized_value


class TestExperienceDates:
    def test_present_becomes_current_with_null_end(self) -> None:
        engine = MergeEngine()
        from candidate_transformer.models import ExtractedCandidate, ExtractedField, SourceMetadata, SourceType

        ext = ExtractedCandidate(
            source_metadata=SourceMetadata(
                source_type=SourceType.ATS_JSON,
                source_id="ats",
                connector="ats_json",
                weight=0.95,
            ),
            fields={
                "experience": ExtractedField(
                    name="experience",
                    value=[{
                        "company": "TechCorp",
                        "title": "Engineer",
                        "start_date": "2020",
                        "end_date": "present",
                    }],
                    confidence=0.9,
                ),
            },
        )
        result = engine.merge([ext])
        assert len(result.experience) == 1
        assert result.experience[0].is_current
        assert result.experience[0].end_date is None


class TestProvenanceCompleteness:
    def test_multi_source_provenance_fields(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([
            INPUTS / "ats_candidate.json",
            INPUTS / "github_schen-dev.json",
            INPUTS / "recruiter.csv",
        ])
        prov = results[0].get("provenance", [])
        fields = {p["field"] for p in prov}
        assert "full_name" in fields or "emails" in fields
        assert "phones" in fields or "skills" in fields
        assert len(prov) >= 5


class TestCustomConfigs:
    def test_minimal_config(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "minimal.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "ats_candidate.json"])
        assert "name" in results[0]
        assert "email" in results[0]

    def test_github_only_config(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "github_only.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "github_schen-dev.json"])
        assert results[0]

    def test_recruiter_config(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "recruiter.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "recruiter.csv", INPUTS / "ats_candidate.json"])
        assert results[0]["name"]


def _load_config(path: Path) -> ProjectionConfig:
    raw = load_json_file(path)
    fields = [ProjectionFieldConfig(**f) for f in raw.get("fields", [])]
    return ProjectionConfig(
        version=raw.get("version", "1.0"),
        source_weights=raw.get("source_weights", {}),
        fields=fields,
        include_overall_confidence=raw.get("include_overall_confidence", True),
        include_provenance=raw.get("include_provenance", True),
    )
