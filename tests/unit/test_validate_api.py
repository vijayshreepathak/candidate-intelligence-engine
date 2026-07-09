"""Tests for validate config checklist API."""

from candidate_transformer.api.server import validate_config, ValidateRequest
from candidate_transformer.validators.engine import ValidationEngine
from candidate_transformer.utils import load_json_file
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from pathlib import Path

EXAMPLES = Path(__file__).parent.parent.parent / "examples"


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


class TestValidateConfigChecklist:
    def test_checklist_does_not_crash(self) -> None:
        config = _load_config(EXAMPLES / "configs" / "default.json")
        checks = ValidationEngine().validate_config_checklist(config)
        assert len(checks) == 8
        assert all("name" in c and "passed" in c for c in checks)

    def test_validate_api_endpoint(self) -> None:
        result = validate_config(ValidateRequest(config="default.json"))
        assert result["checks_total"] == 8
        assert result["checks_passed"] == 8
        assert result["valid"] is True
