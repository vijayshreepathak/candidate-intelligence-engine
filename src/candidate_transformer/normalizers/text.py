"""Text normalization for names, titles, companies."""

from __future__ import annotations

import unicodedata
from typing import Any

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer
from candidate_transformer.utils import normalize_whitespace

COMPANY_SUFFIXES = {"inc", "inc.", "llc", "l.l.c.", "corp", "corp.", "ltd", "ltd.", "co", "co."}


class TextNormalizer(BaseNormalizer):
    """Normalize whitespace, unicode, and capitalization."""

    name = "text"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value)
        normalized = unicodedata.normalize("NFKC", original)
        normalized = normalize_whitespace(normalized)

        return NormalizationResult(
            field="text",
            original_value=original,
            normalized_value=normalized,
            success=True,
            normalizer=self.name,
        )

    def can_normalize(self, field_type: str) -> bool:
        return True


class NameNormalizer(BaseNormalizer):
    """Normalize person names with proper capitalization."""

    name = "name"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        normalized = unicodedata.normalize("NFKC", original)
        normalized = normalize_whitespace(normalized)

        parts = normalized.split()
        capitalized = []
        for part in parts:
            if part.lower() in ("de", "van", "von", "del", "la", "le"):
                capitalized.append(part.lower())
            elif "-" in part:
                capitalized.append("-".join(p.capitalize() for p in part.split("-")))
            else:
                capitalized.append(part.capitalize())

        result = " ".join(capitalized)

        return NormalizationResult(
            field="name",
            original_value=original,
            normalized_value=result,
            success=True,
            normalizer=self.name,
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("name", "full_name")


class CompanyNormalizer(BaseNormalizer):
    """Normalize company names."""

    name = "company"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        normalized = unicodedata.normalize("NFKC", original)
        normalized = normalize_whitespace(normalized)

        words = normalized.split()
        cleaned = [w for w in words if w.lower().rstrip(".") not in COMPANY_SUFFIXES]
        if cleaned:
            normalized = " ".join(cleaned)

        return NormalizationResult(
            field="company",
            original_value=original,
            normalized_value=normalized,
            success=True,
            normalizer=self.name,
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("company", "current_company", "employer")


class TitleNormalizer(BaseNormalizer):
    """Normalize job titles."""

    name = "title"
    _ABBREVIATIONS = {
        "sr": "Senior",
        "sr.": "Senior",
        "jr": "Junior",
        "jr.": "Junior",
        "vp": "VP",
        "svp": "SVP",
        "evp": "EVP",
        "cto": "CTO",
        "ceo": "CEO",
        "cfo": "CFO",
        "coo": "COO",
        "pm": "PM",
        "swe": "SWE",
        "sde": "SDE",
    }

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        normalized = normalize_whitespace(unicodedata.normalize("NFKC", original))

        words = normalized.split()
        expanded = []
        for word in words:
            lower = word.lower()
            if lower in self._ABBREVIATIONS:
                expanded.append(self._ABBREVIATIONS[lower])
            else:
                expanded.append(word)

        result = " ".join(expanded)

        return NormalizationResult(
            field="title",
            original_value=original,
            normalized_value=result,
            success=True,
            normalizer=self.name,
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("title", "job_title", "headline")
