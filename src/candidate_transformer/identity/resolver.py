"""Identity resolution engine for duplicate candidate detection."""

from __future__ import annotations

from candidate_transformer.models import ExtractedCandidate, IdentityMatch
from candidate_transformer.utils import compute_name_similarity


class IdentityResolutionEngine:
    """Detect and group duplicate candidates across sources."""

    EMAIL_MATCH_SCORE = 1.0
    PHONE_MATCH_SCORE = 0.95
    GITHUB_MATCH_SCORE = 0.90
    LINKEDIN_MATCH_SCORE = 0.90
    NAME_MATCH_THRESHOLD = 0.7
    NAME_MATCH_SCORE = 0.60
    MIN_MATCH_SCORE = 0.5

    def resolve(
        self,
        all_extractions: list[list[ExtractedCandidate]],
    ) -> list[list[ExtractedCandidate]]:
        """Group extractions by candidate identity using union-find."""
        if not all_extractions:
            return []

        flat = [ext for group in all_extractions for ext in group]
        n = len(flat)
        if n <= 1:
            return [flat] if flat else []

        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for i in range(n):
            for j in range(i + 1, n):
                match = self._compute_match(flat[i], flat[j])
                if match.match_score >= self.MIN_MATCH_SCORE:
                    union(i, j)

        clusters: dict[int, list[ExtractedCandidate]] = {}
        for i, candidate in enumerate(flat):
            root = find(i)
            clusters.setdefault(root, []).append(candidate)

        return list(clusters.values())

    def _compute_match(
        self,
        a: ExtractedCandidate,
        b: ExtractedCandidate,
    ) -> IdentityMatch:
        """Compute identity match score between two extractions."""
        reasons: list[str] = []
        matched_fields: list[str] = []
        score = 0.0

        emails_a = self._get_list_field(a, "emails")
        emails_b = self._get_list_field(b, "emails")
        if emails_a and emails_b:
            overlap = set(e.lower() for e in emails_a) & set(e.lower() for e in emails_b)
            if overlap:
                score = max(score, self.EMAIL_MATCH_SCORE)
                reasons.append(f"Email match: {overlap.pop()}")
                matched_fields.append("email")

        phones_a = self._get_list_field(a, "phones")
        phones_b = self._get_list_field(b, "phones")
        if phones_a and phones_b:
            norm_a = {self._normalize_phone(p) for p in phones_a}
            norm_b = {self._normalize_phone(p) for p in phones_b}
            overlap = norm_a & norm_b - {""}
            if overlap:
                score = max(score, self.PHONE_MATCH_SCORE)
                reasons.append("Phone match")
                matched_fields.append("phone")

        github_a = self._get_scalar_field(a, "github")
        github_b = self._get_scalar_field(b, "github")
        if github_a and github_b and github_a.lower() == github_b.lower():
            score = max(score, self.GITHUB_MATCH_SCORE)
            reasons.append(f"GitHub match: {github_a}")
            matched_fields.append("github")

        linkedin_a = self._get_link(a, "linkedin")
        linkedin_b = self._get_link(b, "linkedin")
        if linkedin_a and linkedin_b and linkedin_a == linkedin_b:
            score = max(score, self.LINKEDIN_MATCH_SCORE)
            reasons.append("LinkedIn match")
            matched_fields.append("linkedin")

        name_a = self._get_scalar_field(a, "full_name")
        name_b = self._get_scalar_field(b, "full_name")
        if name_a and name_b:
            similarity = compute_name_similarity(name_a, name_b)
            if similarity >= self.NAME_MATCH_THRESHOLD:
                name_score = self.NAME_MATCH_SCORE * similarity
                if name_score > score:
                    score = name_score
                reasons.append(f"Name similarity: {similarity:.2f}")
                matched_fields.append("name")

        return IdentityMatch(
            candidate_ids=[
                a.source_metadata.source_id,
                b.source_metadata.source_id,
            ],
            match_score=score,
            match_reasons=reasons,
            matched_fields=matched_fields,
        )

    def _get_list_field(self, extraction: ExtractedCandidate, name: str) -> list[str]:
        field = extraction.fields.get(name)
        if not field:
            return []
        if isinstance(field.value, list):
            return [str(v) for v in field.value]
        return [str(field.value)]

    def _get_scalar_field(self, extraction: ExtractedCandidate, name: str) -> str | None:
        field = extraction.fields.get(name)
        if not field:
            return None
        return str(field.value) if field.value else None

    def _get_link(self, extraction: ExtractedCandidate, link_type: str) -> str | None:
        links_field = extraction.fields.get("links")
        if links_field and isinstance(links_field.value, dict):
            return links_field.value.get(link_type)

        field = extraction.fields.get(link_type)
        if field:
            return str(field.value)
        return None

    def _normalize_phone(self, phone: str) -> str:
        return "".join(c for c in phone if c.isdigit())[-10:]
