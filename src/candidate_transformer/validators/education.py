"""Strict education record validation."""

from __future__ import annotations

import re
from typing import Any

INSTITUTION_BLOCKLIST = frozenset({
    "POSTGRESQL", "AWS", "DOCKER", "KUBERNETES", "PYTHON", "JAVASCRIPT",
    "TYPESCRIPT", "REACT", "NODE", "JAVA", "GOLANG", "MONGODB", "REDIS",
    "KAFKA", "SPARK", "HADOOP", "UNKNOWN", "EDUCATION", "EXPERIENCE",
    "SKILLS", "PROFILE", "CURRENT", "DEVELOPMENT", "INFRASTRUCTURE",
    "DASHBOARD", "API", "REST", "DEVOPS", "MACHINE", "LEARNING",
})

VALID_DEGREE_PATTERN = re.compile(
    r"^(?:"
    r"B\.?\s*(?:Tech|E\.?|S\.?|A\.?)|Bachelor(?:'s)?(?:\s+of)?(?:\s+\w+)?|"
    r"M\.?\s*(?:Tech|E\.?|S\.?|A\.?|BA)|Master(?:'s)?(?:\s+of)?(?:\s+\w+)?|"
    r"Ph\.?D\.?|Doctor(?:ate)?(?:\s+of)?(?:\s+\w+)?|"
    r"MBA|Associate(?:'s)?(?:\s+of)?(?:\s+\w+)?|"
    r"B\.E\.?|M\.E\.?"
    r")$",
    re.IGNORECASE,
)

INSTITUTION_HINT_PATTERN = re.compile(
    r"(?:University|College|Institute|School|Academy)",
    re.IGNORECASE,
)

MIN_CONFIDENCE = 0.45
MAX_INSTITUTION_LEN = 80


def is_valid_degree(degree: str | None) -> bool:
    if not degree or not degree.strip():
        return False
    cleaned = degree.strip()
    if len(cleaned) < 2:
        return False
    if cleaned.lower() in ("be", "ba", "bs", "ms", "me"):
        return len(cleaned) <= 4 and "." in cleaned or cleaned.isupper()
    return bool(VALID_DEGREE_PATTERN.match(cleaned))


def is_valid_institution(institution: str | None) -> bool:
    if not institution or not institution.strip():
        return False
    cleaned = institution.strip()
    if cleaned.lower() in ("unknown", "n/a", "none", ""):
        return False
    if len(cleaned) > MAX_INSTITUTION_LEN:
        return False
    upper = cleaned.upper()
    for blocked in INSTITUTION_BLOCKLIST:
        if blocked in upper:
            return False
    alpha_words = [w for w in re.findall(r"[A-Za-z]{2,}", cleaned)]
    if INSTITUTION_HINT_PATTERN.search(cleaned):
        return len(alpha_words) >= 1
    return len(alpha_words) >= 2


def is_valid_education_entry(
    entry: dict[str, Any],
    *,
    source_confidence: float = 1.0,
) -> bool:
    """Return True only if education record passes strict validation."""
    if not isinstance(entry, dict):
        return False
    institution = str(entry.get("institution", "")).strip()
    degree = entry.get("degree")
    if not is_valid_institution(institution):
        return False
    if degree is not None and not is_valid_degree(str(degree)):
        return False
    if source_confidence * 0.65 < MIN_CONFIDENCE and not INSTITUTION_HINT_PATTERN.search(institution):
        return False
    return True


def filter_education_entries(
    entries: list[dict[str, Any]],
    *,
    source_confidence: float = 1.0,
) -> list[dict[str, Any]]:
    return [
        e for e in entries
        if isinstance(e, dict) and is_valid_education_entry(e, source_confidence=source_confidence)
    ]
