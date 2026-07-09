"""Unit tests for source connectors."""

from pathlib import Path

from candidate_transformer.connectors.ats.json_connector import ATSJSONConnector
from candidate_transformer.connectors.csv.recruiter import RecruiterCSVConnector
from candidate_transformer.connectors.github.api_connector import GitHubAPIConnector
from candidate_transformer.connectors.notes.recruiter_notes import RecruiterNotesConnector
from candidate_transformer.connectors.registry import ConnectorRegistry

EXAMPLES = Path(__file__).parent.parent.parent / "examples" / "sample_inputs"


class TestRecruiterCSVConnector:
    def test_load_and_extract(self) -> None:
        connector = RecruiterCSVConnector()
        path = EXAMPLES / "recruiter.csv"
        raw = connector.load(path)
        assert len(raw) == 1

        errors = connector.validate(raw)
        assert len(errors) == 0

        result = connector.extract(raw, source_path=path)
        assert len(result.candidates) == 1

        candidate = result.candidates[0]
        assert "full_name" in candidate.fields
        assert candidate.fields["full_name"].value == "Sarah Chen"
        assert "emails" in candidate.fields

    def test_empty_csv(self) -> None:
        connector = RecruiterCSVConnector()
        errors = connector.validate([])
        assert "empty" in errors[0].lower()


class TestATSJSONConnector:
    def test_load_and_extract(self) -> None:
        connector = ATSJSONConnector()
        path = EXAMPLES / "ats_candidate.json"
        raw = connector.load(path)
        errors = connector.validate(raw)
        assert len(errors) == 0

        result = connector.extract(raw, source_path=path)
        assert len(result.candidates) == 1

        candidate = result.candidates[0]
        assert candidate.fields["full_name"].value == "Sarah Chen"
        assert "experience" in candidate.fields
        assert "education" in candidate.fields

    def test_candidates_array(self) -> None:
        connector = ATSJSONConnector()
        raw = {"candidates": [{"name": "Test", "email": "test@test.com"}]}
        result = connector.extract(raw)
        assert len(result.candidates) == 1


class TestGitHubAPIConnector:
    def test_extract_from_cached(self) -> None:
        connector = GitHubAPIConnector()
        path = EXAMPLES / "github_schen-dev.json"
        raw = connector.load(path)
        result = connector.extract(raw, source_path=path)

        assert len(result.candidates) == 1
        candidate = result.candidates[0]
        assert candidate.fields["github"].value == "schen-dev"
        assert "skills" in candidate.fields

    def test_skill_extraction_from_repos(self) -> None:
        connector = GitHubAPIConnector()
        repos = [
            {"language": "Python", "topics": ["ml"]},
            {"language": "JavaScript", "topics": ["react"]},
        ]
        skills = connector._extract_skills_from_repos(repos)
        assert "Python" in skills
        assert "JavaScript" in skills


class TestRecruiterNotesConnector:
    def test_extract_notes(self) -> None:
        connector = RecruiterNotesConnector()
        path = EXAMPLES / "recruiter_notes.txt"
        raw = connector.load(path)
        result = connector.extract(raw, source_path=path)

        assert len(result.candidates) == 1
        candidate = result.candidates[0]
        assert "full_name" in candidate.fields
        assert candidate.fields["full_name"].value == "Sarah Chen"


class TestConnectorRegistry:
    def test_auto_detect_csv(self) -> None:
        registry = ConnectorRegistry()
        connector = registry.detect(EXAMPLES / "recruiter.csv")
        assert connector is not None
        assert connector.connector_name == "recruiter_csv"

    def test_auto_detect_json(self) -> None:
        registry = ConnectorRegistry()
        connector = registry.detect(EXAMPLES / "ats_candidate.json")
        assert connector is not None
        assert connector.connector_name == "ats_json"

    def test_auto_detect_github(self) -> None:
        registry = ConnectorRegistry()
        connector = registry.detect(EXAMPLES / "github_schen-dev.json")
        assert connector is not None
        assert connector.connector_name == "github_api"

    def test_available_connectors(self) -> None:
        registry = ConnectorRegistry()
        assert len(registry.available_connectors) == 5
