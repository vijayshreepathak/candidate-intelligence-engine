"""ISO 3166-1 alpha-2 country normalization."""

from __future__ import annotations

from typing import Any

import pycountry

from candidate_transformer.models import Location, NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer

COUNTRY_ALIASES: dict[str, str] = {
    "usa": "US",
    "u.s.a.": "US",
    "u.s.": "US",
    "us": "US",
    "united states": "US",
    "united states of america": "US",
    "america": "US",
    "uk": "GB",
    "u.k.": "GB",
    "united kingdom": "GB",
    "great britain": "GB",
    "britain": "GB",
    "england": "GB",
    "india": "IN",
    "republic of india": "IN",
    "in": "IN",
    "canada": "CA",
    "australia": "AU",
    "germany": "DE",
    "france": "FR",
    "japan": "JP",
    "china": "CN",
    "brazil": "BR",
    "mexico": "MX",
    "singapore": "SG",
    "netherlands": "NL",
    "holland": "NL",
    "switzerland": "CH",
    "sweden": "SE",
    "norway": "NO",
    "denmark": "DK",
    "finland": "FI",
    "ireland": "IE",
    "spain": "ES",
    "italy": "IT",
    "south korea": "KR",
    "korea": "KR",
    "israel": "IL",
    "uae": "AE",
    "united arab emirates": "AE",
}


class CountryNormalizer(BaseNormalizer):
    """Normalize country names to ISO 3166-1 alpha-2 codes."""

    name = "country"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        lower = original.lower()

        if len(original) == 2 and original.isalpha():
            return NormalizationResult(
                field="country",
                original_value=original,
                normalized_value=original.upper(),
                success=True,
                normalizer=self.name,
                metadata={"match_type": "iso_code"},
            )

        if lower in COUNTRY_ALIASES:
            return NormalizationResult(
                field="country",
                original_value=original,
                normalized_value=COUNTRY_ALIASES[lower],
                success=True,
                normalizer=self.name,
                metadata={"match_type": "alias"},
            )

        try:
            country = pycountry.countries.lookup(original)
            return NormalizationResult(
                field="country",
                original_value=original,
                normalized_value=country.alpha_2,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "pycountry", "name": country.name},
            )
        except LookupError:
            return NormalizationResult(
                field="country",
                original_value=original,
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Unknown country: {original}"],
            )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("country", "country_code", "location")


def normalize_location_parts(
    raw: str,
    *,
    normalizer_registry: Any | None = None,
) -> Location:
    """Parse a location string into city, region, ISO country_code, preserving raw."""
    from candidate_transformer.normalizers.registry import get_default_registry

    registry = normalizer_registry or get_default_registry()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    city = parts[0] if parts else None
    region_raw = parts[1] if len(parts) > 1 else None
    country_raw = parts[2] if len(parts) > 2 else None

    region: str | None = None
    if region_raw:
        state_norm = registry.normalize("region", region_raw)
        region = str(state_norm.normalized_value) if state_norm.success else region_raw

    country_code: str | None = None
    if country_raw:
        country_norm = registry.normalize("country", country_raw)
        if country_norm.success and country_norm.normalized_value:
            country_code = str(country_norm.normalized_value)

    return Location(city=city, region=region, country_code=country_code, raw=raw)
