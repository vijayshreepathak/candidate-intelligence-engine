"""URL and GitHub username normalization."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer


class URLNormalizer(BaseNormalizer):
    """Normalize URLs to canonical form."""

    name = "url"

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()

        if not original.startswith(("http://", "https://")):
            original = f"https://{original}"

        try:
            parsed = urlparse(original)
            normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"
            if parsed.query:
                normalized += f"?{parsed.query}"

            return NormalizationResult(
                field="url",
                original_value=str(value),
                normalized_value=normalized,
                success=True,
                normalizer=self.name,
                metadata={"domain": parsed.netloc},
            )
        except Exception as e:
            return NormalizationResult(
                field="url",
                original_value=str(value),
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Invalid URL: {value}"],
                metadata={"error": str(e)},
            )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("url", "links", "linkedin", "portfolio")


class GitHubNormalizer(BaseNormalizer):
    """Normalize GitHub usernames and URLs."""

    name = "github"
    _USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$")
    _URL_PATTERN = re.compile(r"github\.com/([a-zA-Z0-9-]+)")

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()

        url_match = self._URL_PATTERN.search(original)
        if url_match:
            username = url_match.group(1)
        elif original.startswith("@"):
            username = original[1:]
        else:
            username = original

        username = username.strip().lower()

        if self._USERNAME_PATTERN.match(username):
            return NormalizationResult(
                field="github",
                original_value=original,
                normalized_value=username,
                success=True,
                normalizer=self.name,
                metadata={
                    "username": username,
                    "profile_url": f"https://github.com/{username}",
                },
            )

        return NormalizationResult(
            field="github",
            original_value=original,
            normalized_value=None,
            success=False,
            normalizer=self.name,
            warnings=[f"Invalid GitHub username: {original}"],
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("github", "github_username")


class LinkedInNormalizer(BaseNormalizer):
    """Normalize LinkedIn profile URLs."""

    name = "linkedin"
    _PATTERN = re.compile(
        r"(?:https?://)?(?:www\.)?linkedin\.com/in/([a-zA-Z0-9_-]+)/?",
        re.IGNORECASE,
    )

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        match = self._PATTERN.search(original)

        if match:
            slug = match.group(1)
            normalized = f"https://www.linkedin.com/in/{slug}"
            return NormalizationResult(
                field="linkedin",
                original_value=original,
                normalized_value=normalized,
                success=True,
                normalizer=self.name,
                metadata={"slug": slug},
            )

        return NormalizationResult(
            field="linkedin",
            original_value=original,
            normalized_value=None,
            success=False,
            normalizer=self.name,
            warnings=[f"Invalid LinkedIn URL: {original}"],
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("linkedin", "linkedin_url")
