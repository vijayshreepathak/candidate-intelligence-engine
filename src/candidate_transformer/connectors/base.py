"""Base source connector interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from candidate_transformer.models import ExtractionResult, SourceMetadata, SourceType


class SourceConnector(ABC):
    """Abstract base for all source connectors.

    Each connector implements load → validate → extract → normalize → metadata.
    Adding a new source requires implementing this interface in a single file.
    """

    source_type: SourceType
    connector_name: str

    @abstractmethod
    def load(self, source_path: Path, **kwargs: Any) -> Any:
        """Load raw data from source."""
        ...

    @abstractmethod
    def validate(self, raw_data: Any) -> list[str]:
        """Validate loaded data, return list of validation errors."""
        ...

    @abstractmethod
    def extract(self, raw_data: Any, *, source_path: Path | None = None) -> ExtractionResult:
        """Extract candidate records from raw data."""
        ...

    def metadata(self, source_path: Path) -> SourceMetadata:
        """Return metadata about the source."""
        return SourceMetadata(
            source_type=self.source_type,
            source_id=source_path.stem,
            connector=self.connector_name,
            file_path=str(source_path),
        )

    def normalize_extraction(self, result: ExtractionResult) -> ExtractionResult:
        """Post-extraction normalization hook. Override if needed."""
        return result
