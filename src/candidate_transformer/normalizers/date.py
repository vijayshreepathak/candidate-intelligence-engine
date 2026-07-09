"""Date normalization."""

from __future__ import annotations

import re
from typing import Any

from dateutil import parser as date_parser

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer


class DateNormalizer(BaseNormalizer):
    """Normalize dates to ISO format (YYYY-MM or YYYY-MM-DD)."""

    name = "date"
    _PATTERNS = [
        (r"^(\d{4})-(\d{2})-(\d{2})$", "%Y-%m-%d"),
        (r"^(\d{4})-(\d{2})$", "%Y-%m"),
        (r"^(\d{4})$", "%Y"),
        (r"^(\d{1,2})/(\d{1,2})/(\d{4})$", None),
        (r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})$", None),
        (r"^present$", None),
        (r"^current$", None),
    ]

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()

        if original.lower() in ("present", "current", "now", "ongoing"):
            return NormalizationResult(
                field="date",
                original_value=original,
                normalized_value=None,
                success=True,
                normalizer=self.name,
                metadata={"is_current": True},
            )

        for pattern, _ in self._PATTERNS:
            if re.match(pattern, original, re.IGNORECASE):
                break

        try:
            parsed = date_parser.parse(original, fuzzy=True)
            if (parsed.day == 1 and "/" not in original and "-" not in original[4:]) or (parsed.day == 1 and len(original) <= 7):
                normalized = parsed.strftime("%Y-%m")
            else:
                normalized = parsed.strftime("%Y-%m-%d")

            return NormalizationResult(
                field="date",
                original_value=original,
                normalized_value=normalized,
                success=True,
                normalizer=self.name,
                metadata={"parsed": parsed.isoformat()},
            )
        except (ValueError, OverflowError) as e:
            return NormalizationResult(
                field="date",
                original_value=original,
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Could not parse date: {original}"],
                metadata={"error": str(e)},
            )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("date", "start_date", "end_date")
