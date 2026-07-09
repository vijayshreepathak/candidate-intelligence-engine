"""Email normalization."""

from __future__ import annotations

import re
from typing import Any

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer


class EmailNormalizer(BaseNormalizer):
    """Normalize and validate email addresses."""

    name = "email"
    _EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        normalized = original.lower()
        valid = bool(self._EMAIL_PATTERN.match(normalized))

        return NormalizationResult(
            field="email",
            original_value=original,
            normalized_value=normalized if valid else None,
            success=valid,
            normalizer=self.name,
            warnings=[] if valid else [f"Invalid email format: {original}"],
            metadata={"valid": valid},
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("email", "emails")
