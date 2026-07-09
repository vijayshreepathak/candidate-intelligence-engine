"""GitHub API source connector."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests

from candidate_transformer.connectors.base import SourceConnector
from candidate_transformer.exceptions import ConnectorError
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    ExtractionResult,
    SourceType,
)


class GitHubAPIConnector(SourceConnector):
    """Connector for GitHub API user profiles.

    Supports both live API calls and cached JSON responses.
    """

    source_type = SourceType.GITHUB_API
    connector_name = "github_api"
    DEFAULT_WEIGHT = 0.82
    API_BASE = "https://api.github.com"

    def load(self, source_path: Path, **kwargs: Any) -> dict[str, Any]:
        """Load GitHub data from file or API."""
        use_cache = kwargs.get("use_cache", True)

        if source_path.exists() and use_cache:
            with source_path.open(encoding="utf-8") as f:
                return json.load(f)

        username = kwargs.get("username") or source_path.stem
        return self._fetch_from_api(username, kwargs.get("token"))

    def _fetch_from_api(self, username: str, token: str | None = None) -> dict[str, Any]:
        """Fetch user profile from GitHub API."""
        headers = {"Accept": "application/vnd.github.v3+json"}
        if token:
            headers["Authorization"] = f"token {token}"

        try:
            response = requests.get(
                f"{self.API_BASE}/users/{username}",
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()
            user_data: dict[str, Any] = response.json()

            repos_response = requests.get(
                f"{self.API_BASE}/users/{username}/repos",
                headers=headers,
                params={"sort": "updated", "per_page": 30},
                timeout=10,
            )
            if repos_response.ok:
                user_data["_repos"] = repos_response.json()

            return user_data
        except requests.RequestException as e:
            raise ConnectorError(
                f"GitHub API request failed: {e}",
                connector=self.connector_name,
            ) from e

    def validate(self, raw_data: dict[str, Any]) -> list[str]:
        """Validate GitHub API response."""
        errors: list[str] = []
        if "login" not in raw_data and "message" in raw_data:
            errors.append(f"GitHub API error: {raw_data.get('message', 'unknown')}")
        return errors

    def extract(self, raw_data: dict[str, Any], *, source_path: Path | None = None) -> ExtractionResult:
        """Extract candidate data from GitHub profile."""
        import time

        start = time.perf_counter()
        metadata = self.metadata(source_path) if source_path else self._default_metadata()
        metadata.weight = self.DEFAULT_WEIGHT

        fields: dict[str, ExtractedField] = {}

        if raw_data.get("name"):
            fields["full_name"] = ExtractedField(
                name="full_name",
                value=raw_data["name"],
                confidence=metadata.weight * 0.9,
            )

        if raw_data.get("email"):
            fields["emails"] = ExtractedField(
                name="emails",
                value=[raw_data["email"]],
                confidence=metadata.weight,
            )

        if raw_data.get("bio"):
            fields["headline"] = ExtractedField(
                name="headline",
                value=raw_data["bio"],
                confidence=metadata.weight * 0.8,
            )

        if raw_data.get("location"):
            fields["location"] = ExtractedField(
                name="location",
                value=raw_data["location"],
                confidence=metadata.weight * 0.7,
            )

        login = raw_data.get("login", "")
        if login:
            fields["github"] = ExtractedField(
                name="github",
                value=login,
                confidence=metadata.weight,
            )
            fields["links"] = ExtractedField(
                name="links",
                value={"github": f"https://github.com/{login}"},
                confidence=metadata.weight,
            )

        if raw_data.get("blog"):
            blog = raw_data["blog"]
            if blog:
                links = fields.get("links", ExtractedField(name="links", value={}, confidence=0))
                link_dict = links.value if isinstance(links.value, dict) else {}
                link_dict["portfolio"] = blog
                fields["links"] = ExtractedField(
                    name="links",
                    value=link_dict,
                    confidence=metadata.weight * 0.7,
                )

        skills = self._extract_skills_from_repos(raw_data.get("_repos", []))
        if skills:
            fields["skills"] = ExtractedField(
                name="skills",
                value=skills,
                confidence=metadata.weight * 0.75,
            )

        company = raw_data.get("company")
        if company:
            fields["current_company"] = ExtractedField(
                name="current_company",
                value=company.lstrip("@"),
                confidence=metadata.weight * 0.6,
            )

        candidate = ExtractedCandidate(
            source_metadata=metadata,
            fields=fields,
            extraction_method="github_api",
        )

        duration = (time.perf_counter() - start) * 1000

        return ExtractionResult(
            candidates=[candidate],
            metadata=metadata,
            duration_ms=duration,
        )

    def _extract_skills_from_repos(self, repos: list[dict[str, Any]]) -> list[str]:
        """Extract programming languages/skills from repositories."""
        languages: dict[str, int] = {}
        topics: set[str] = set()

        for repo in repos:
            lang = repo.get("language")
            if lang:
                languages[lang] = languages.get(lang, 0) + 1
            for topic in repo.get("topics", []):
                topics.add(topic)

        skills = sorted(languages.keys(), key=lambda x: languages[x], reverse=True)
        skills.extend(sorted(topics - set(skills)))
        return skills[:20]

    def _default_metadata(self) -> Any:
        from candidate_transformer.models import SourceMetadata

        return SourceMetadata(
            source_type=self.source_type,
            source_id="github_inline",
            connector=self.connector_name,
            weight=self.DEFAULT_WEIGHT,
        )
