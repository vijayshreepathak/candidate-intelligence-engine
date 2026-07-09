"""Normalizer registry for pluggable field normalization."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer
from candidate_transformer.normalizers.date import DateNormalizer
from candidate_transformer.normalizers.email import EmailNormalizer
from candidate_transformer.normalizers.country import CountryNormalizer
from candidate_transformer.normalizers.location_states import StateNormalizer
from candidate_transformer.normalizers.phone import PhoneNormalizer
from candidate_transformer.normalizers.skill import SkillNormalizer
from candidate_transformer.normalizers.text import (
    CompanyNormalizer,
    NameNormalizer,
    TextNormalizer,
    TitleNormalizer,
)
from candidate_transformer.normalizers.url import (
    GitHubNormalizer,
    LinkedInNormalizer,
    URLNormalizer,
)


class NormalizerRegistry:
    """Registry for field normalizers with caching support."""

    def __init__(self) -> None:
        self._normalizers: dict[str, BaseNormalizer] = {}
        self._field_map: dict[str, str] = {}
        self._cache: dict[str, NormalizationResult] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register all built-in normalizers."""
        defaults: list[BaseNormalizer] = [
            EmailNormalizer(),
            PhoneNormalizer(),
            SkillNormalizer(),
            DateNormalizer(),
            CountryNormalizer(),
            StateNormalizer(),
            URLNormalizer(),
            GitHubNormalizer(),
            LinkedInNormalizer(),
            TextNormalizer(),
            NameNormalizer(),
            CompanyNormalizer(),
            TitleNormalizer(),
        ]
        for normalizer in defaults:
            self.register(normalizer)

    def register(self, normalizer: BaseNormalizer) -> None:
        """Register a normalizer instance."""
        self._normalizers[normalizer.name] = normalizer

    def map_field(self, field_name: str, normalizer_name: str) -> None:
        """Map a field name to a specific normalizer."""
        self._field_map[field_name] = normalizer_name

    def get_normalizer(self, field_type: str) -> BaseNormalizer | None:
        """Get the appropriate normalizer for a field type."""
        if field_type in self._field_map:
            return self._normalizers.get(self._field_map[field_type])

        for normalizer in self._normalizers.values():
            if normalizer.can_normalize(field_type):
                return normalizer
        return self._normalizers.get("text")

    def normalize(
        self,
        field_type: str,
        value: Any,
        *,
        context: dict[str, Any] | None = None,
        use_cache: bool = True,
    ) -> NormalizationResult:
        """Normalize a value using the appropriate normalizer."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return NormalizationResult(
                field=field_type,
                original_value=value,
                normalized_value=None,
                success=False,
                normalizer="none",
                warnings=["Empty value"],
            )

        cache_key = f"{field_type}:{value}"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        normalizer = self.get_normalizer(field_type)
        if normalizer is None:
            return NormalizationResult(
                field=field_type,
                original_value=value,
                normalized_value=value,
                success=True,
                normalizer="passthrough",
            )

        result = normalizer.normalize(value, context=context)

        if use_cache:
            self._cache[cache_key] = result

        return result

    def normalize_list(
        self,
        field_type: str,
        values: list[Any],
        *,
        context: dict[str, Any] | None = None,
    ) -> list[NormalizationResult]:
        """Normalize a list of values, deduplicating results."""
        results: list[NormalizationResult] = []
        seen: set[str] = set()

        for value in values:
            result = self.normalize(field_type, value, context=context)
            if result.success and result.normalized_value is not None:
                key = str(result.normalized_value)
                if key not in seen:
                    seen.add(key)
                    results.append(result)
            elif not result.success:
                results.append(result)

        return results

    def clear_cache(self) -> None:
        """Clear the normalization cache."""
        self._cache.clear()

    @property
    def cache_size(self) -> int:
        """Return current cache size."""
        return len(self._cache)


@lru_cache(maxsize=1)
def get_default_registry() -> NormalizerRegistry:
    """Get the singleton default normalizer registry."""
    return NormalizerRegistry()
