"""Base normalizer interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from candidate_transformer.models import NormalizationResult


class BaseNormalizer(ABC):
    """Abstract base for all field normalizers."""

    name: str = "base"

    @abstractmethod
    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        """Normalize a field value."""
        ...

    def can_normalize(self, field_type: str) -> bool:
        """Check if this normalizer handles the given field type."""
        return False
