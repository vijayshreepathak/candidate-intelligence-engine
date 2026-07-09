"""Golden output tests for regression detection."""

from pathlib import Path

from candidate_transformer.core.pipeline import TransformationPipeline
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from candidate_transformer.utils import load_json_file

EXAMPLES = Path(__file__).parent.parent.parent / "examples"
INPUTS = EXAMPLES / "sample_inputs"
GOLDEN = Path(__file__).parent / "fixtures"


class TestGoldenOutputs:
    def test_ats_golden_output(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "ats_candidate.json"])
        result = results[0]

        assert result["full_name"] == "Sarah Chen"
        assert result["primary_email"] == "sarah.chen@techcorp.com"
        assert result["primary_phone"] == "+14155550142"
        assert result["years_experience"] == 8.0
        assert isinstance(result["skills"], list)
        assert len(result["skills"]) > 0
        assert "Python" in result["skills"]
        assert "overall_confidence" in result

    def test_multi_source_skill_merge(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([
            INPUTS / "ats_candidate.json",
            INPUTS / "github_schen-dev.json",
        ])
        result = results[0]
        skills = result.get("skills", [])

        assert "Python" in skills
        assert "JavaScript" in skills
        assert "React" in skills

    def test_phone_normalization_golden(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "recruiter.csv"])
        result = results[0]

        phone = result.get("primary_phone")
        assert phone is not None
        assert phone.startswith("+1")

    def test_deterministic_output(self) -> None:
        """Same inputs must produce identical output."""
        config = _load_config(EXAMPLES / "configs" / "default.json")

        results1 = TransformationPipeline(config).run([INPUTS / "ats_candidate.json"])
        results2 = TransformationPipeline(config).run([INPUTS / "ats_candidate.json"])

        assert results1[0]["candidate_id"] == results2[0]["candidate_id"]
        assert results1[0]["primary_email"] == results2[0]["primary_email"]
        assert results1[0]["skills"] == results2[0]["skills"]

    def test_recruiter_config_golden(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "recruiter.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([
            INPUTS / "recruiter.csv",
            INPUTS / "ats_candidate.json",
        ])
        result = results[0]

        assert result["name"] == "Sarah Chen"
        assert result["email"] == "sarah.chen@techcorp.com"
        assert "provenance" not in result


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
