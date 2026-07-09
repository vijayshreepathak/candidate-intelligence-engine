"""US state normalization."""

from __future__ import annotations

from typing import Any

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer

US_STATES: dict[str, str] = {
    "california": "CA",
    "ca": "CA",
    "new york": "NY",
    "ny": "NY",
    "texas": "TX",
    "tx": "TX",
    "washington": "WA",
    "wa": "WA",
    "massachusetts": "MA",
    "ma": "MA",
    "illinois": "IL",
    "il": "IL",
    "florida": "FL",
    "fl": "FL",
    "colorado": "CO",
    "co": "CO",
    "oregon": "OR",
    "or": "OR",
    "virginia": "VA",
    "va": "VA",
    "georgia": "GA",
    "ga": "GA",
    "pennsylvania": "PA",
    "pa": "PA",
    "ohio": "OH",
    "oh": "OH",
    "michigan": "MI",
    "mi": "MI",
    "new jersey": "NJ",
    "nj": "NJ",
    "arizona": "AZ",
    "az": "AZ",
    "north carolina": "NC",
    "nc": "NC",
}


class StateNormalizer(BaseNormalizer):
    """Normalize US state names to abbreviations."""

    name = "state"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        lower = original.lower()

        if len(original) == 2 and original.isalpha():
            return NormalizationResult(
                field="state",
                original_value=original,
                normalized_value=original.upper(),
                success=True,
                normalizer=self.name,
            )

        if lower in US_STATES:
            return NormalizationResult(
                field="state",
                original_value=original,
                normalized_value=US_STATES[lower],
                success=True,
                normalizer=self.name,
            )

        return NormalizationResult(
            field="state",
            original_value=original,
            normalized_value=original,
            success=True,
            normalizer=self.name,
            metadata={"match_type": "passthrough"},
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("state", "region")
