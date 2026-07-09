"""Phone normalization to E.164 format."""

from __future__ import annotations

from typing import Any

import phonenumbers
from phonenumbers import NumberParseException

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer


class PhoneNormalizer(BaseNormalizer):
    """Normalize phone numbers to E.164 international format."""

    name = "phone"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        default_region = (context or {}).get("default_region", "US")

        try:
            parsed = phonenumbers.parse(original, default_region)
            valid = phonenumbers.is_valid_number(parsed)
            possible = phonenumbers.is_possible_number(parsed)
            e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
            country = phonenumbers.region_code_for_number(parsed)

            return NormalizationResult(
                field="phone",
                original_value=original,
                normalized_value=e164 if (valid or possible) else None,
                success=valid or possible,
                normalizer=self.name,
                warnings=[] if valid else [f"Phone possibly invalid: {original}"],
                metadata={
                    "valid": valid,
                    "possible": possible,
                    "country": country,
                    "e164": e164,
                    "reason": None if valid else "number_not_valid",
                },
            )
        except NumberParseException as e:
            return NormalizationResult(
                field="phone",
                original_value=original,
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Failed to parse phone: {original}"],
                metadata={"valid": False, "possible": False, "reason": str(e)},
            )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("phone", "phones")
