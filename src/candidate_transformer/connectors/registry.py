"""Connector registry for automatic source detection."""

from __future__ import annotations

from pathlib import Path

from candidate_transformer.connectors.ats.json_connector import ATSJSONConnector
from candidate_transformer.connectors.base import SourceConnector
from candidate_transformer.connectors.csv.recruiter import RecruiterCSVConnector
from candidate_transformer.connectors.github.api_connector import GitHubAPIConnector
from candidate_transformer.connectors.notes.recruiter_notes import RecruiterNotesConnector
from candidate_transformer.connectors.resume.pdf_connector import ResumePDFConnector
from candidate_transformer.models import SourceType


class ConnectorRegistry:
    """Registry for source connectors with auto-detection."""

    def __init__(self) -> None:
        self._connectors: dict[SourceType, SourceConnector] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register all built-in connectors."""
        defaults: list[SourceConnector] = [
            RecruiterCSVConnector(),
            ATSJSONConnector(),
            GitHubAPIConnector(),
            ResumePDFConnector(),
            RecruiterNotesConnector(),
        ]
        for connector in defaults:
            self.register(connector)

    def register(self, connector: SourceConnector) -> None:
        """Register a connector instance."""
        self._connectors[connector.source_type] = connector

    def get(self, source_type: SourceType) -> SourceConnector | None:
        """Get connector by source type."""
        return self._connectors.get(source_type)

    def detect(self, path: Path) -> SourceConnector | None:
        """Auto-detect connector based on file path and content."""
        suffix = path.suffix.lower()
        name_lower = path.stem.lower()

        if suffix == ".csv":
            return self._connectors.get(SourceType.RECRUITER_CSV)
        if suffix == ".json":
            if "github" in name_lower:
                return self._connectors.get(SourceType.GITHUB_API)
            return self._connectors.get(SourceType.ATS_JSON)
        if suffix == ".pdf":
            return self._connectors.get(SourceType.RESUME_PDF)
        if suffix in (".txt", ".md", ".notes"):
            if "note" in name_lower:
                return self._connectors.get(SourceType.RECRUITER_NOTES)
            return self._connectors.get(SourceType.RECRUITER_NOTES)

        return None

    @property
    def available_connectors(self) -> list[str]:
        """List available connector names."""
        return [c.connector_name for c in self._connectors.values()]


def get_default_registry() -> ConnectorRegistry:
    """Get the default connector registry."""
    return ConnectorRegistry()
