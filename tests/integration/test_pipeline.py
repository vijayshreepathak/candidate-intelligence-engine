"""Integration tests for the full pipeline."""

from pathlib import Path

from candidate_transformer.core.pipeline import TransformationPipeline
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from candidate_transformer.utils import load_json_file

EXAMPLES = Path(__file__).parent.parent.parent / "examples"
INPUTS = EXAMPLES / "sample_inputs"
CONFIGS = EXAMPLES / "configs"


class TestFullPipeline:
    def test_multi_source_pipeline(self) -> None:
        config = _load_config(CONFIGS / "default.json")
        pipeline = TransformationPipeline(config)

        input_paths = [
            INPUTS / "recruiter.csv",
            INPUTS / "ats_candidate.json",
            INPUTS / "github_schen-dev.json",
            INPUTS / "recruiter_notes.txt",
        ]

        results = pipeline.run(input_paths)
        assert len(results) >= 1

        result = results[0]
        assert "candidate_id" in result
        assert result.get("full_name") or result.get("primary_email")

        summary = pipeline.get_summary()
        assert summary.processed >= 1
        assert summary.duration_ms > 0
        assert len(summary.sources_processed) >= 3

    def test_csv_only_pipeline(self) -> None:
        config = _load_config(CONFIGS / "minimal.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "recruiter.csv"])

        assert len(results) == 1
        result = results[0]
        assert result.get("name") == "Sarah Chen"
        assert result.get("email") == "sarah.chen@techcorp.com"

    def test_ats_only_pipeline(self) -> None:
        config = _load_config(CONFIGS / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "ats_candidate.json"])

        result = results[0]
        assert result.get("full_name") == "Sarah Chen"
        assert result.get("primary_email") == "sarah.chen@techcorp.com"
        assert result.get("years_experience") == 8.0

    def test_github_only_pipeline(self) -> None:
        config = _load_config(CONFIGS / "github_only.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "github_schen-dev.json"])

        result = results[0]
        assert result.get("name") == "Sarah Chen"
        assert "skills" in result

    def test_pipeline_with_output_file(self, tmp_path: Path) -> None:
        config = _load_config(CONFIGS / "minimal.json")
        pipeline = TransformationPipeline(config)
        output = tmp_path / "output.json"

        pipeline.run([INPUTS / "recruiter.csv"], output_path=output)
        assert output.exists()

        import json
        with output.open() as f:
            data = json.load(f)
        assert data["name"] == "Sarah Chen"

    def test_malformed_input_handled(self) -> None:
        config = _load_config(CONFIGS / "minimal.json")
        pipeline = TransformationPipeline(config)

        bad_file = INPUTS / "nonexistent.csv"
        results = pipeline.run([INPUTS / "recruiter.csv", bad_file])
        assert len(results) >= 1

    def test_merge_decisions_generated(self) -> None:
        config = _load_config(CONFIGS / "default.json")
        pipeline = TransformationPipeline(config)

        input_paths = [
            INPUTS / "recruiter.csv",
            INPUTS / "ats_candidate.json",
        ]
        pipeline.run(input_paths)
        summary = pipeline.get_summary()
        assert len(summary.merge_decisions) > 0

    def test_provenance_in_output(self) -> None:
        config = _load_config(CONFIGS / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([INPUTS / "ats_candidate.json"])

        result = results[0]
        assert "provenance" in result
        assert len(result["provenance"]) > 0

    def test_overall_confidence(self) -> None:
        config = _load_config(CONFIGS / "default.json")
        pipeline = TransformationPipeline(config)
        results = pipeline.run([
            INPUTS / "ats_candidate.json",
            INPUTS / "github_schen-dev.json",
        ])

        result = results[0]
        assert "overall_confidence" in result
        assert 0 < result["overall_confidence"] <= 1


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
