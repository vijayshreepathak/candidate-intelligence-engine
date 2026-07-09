"""Utility functions for the transformation pipeline."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from candidate_transformer.models import FieldConfidence


def generate_candidate_id(*identifiers: str) -> str:
    """Generate deterministic candidate ID from identifiers."""
    normalized = "|".join(sorted(i.lower().strip() for i in identifiers if i))
    if not normalized:
        return hashlib.sha256(b"unknown").hexdigest()[:16]
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


def normalize_whitespace(value: str) -> str:
    """Collapse whitespace and strip."""
    return re.sub(r"\s+", " ", value).strip()


def safe_get_nested(data: dict[str, Any], path: str) -> Any:
    """Safely traverse a nested dict using dot/bracket notation."""
    if not path:
        return data

    current: Any = data
    parts = re.split(r"\.|\[|\]", path)
    parts = [p for p in parts if p]

    for part in parts:
        if current is None:
            return None
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list):
            try:
                idx = int(part)
                current = current[idx] if 0 <= idx < len(current) else None
            except (ValueError, IndexError):
                return None
        else:
            return None
    return current


def compute_name_similarity(name1: str, name2: str) -> float:
    """Compute similarity between two names using token overlap."""
    if not name1 or not name2:
        return 0.0

    tokens1 = set(name1.lower().split())
    tokens2 = set(name2.lower().split())

    if not tokens1 or not tokens2:
        return 0.0

    intersection = tokens1 & tokens2
    union = tokens1 | tokens2
    return len(intersection) / len(union)


def load_json_file(path: Path) -> dict[str, Any]:
    """Load and parse a JSON file."""
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_json_file(path: Path, data: Any, *, indent: int = 2) -> None:
    """Save data to a JSON file with deterministic ordering."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, sort_keys=True, default=_json_serializer)


def _json_serializer(obj: Any) -> Any:
    """JSON serializer for non-standard types."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def create_field_confidence(
    score: float,
    reason: str,
    *,
    sources: list[str] | None = None,
    validation_score: float = 1.0,
    normalization_success: bool = True,
    cross_source_agreement: float = 0.0,
) -> FieldConfidence:
    """Factory for creating explainable field confidence."""
    return FieldConfidence(
        score=min(1.0, max(0.0, score)),
        reason=reason,
        contributing_sources=sources or [],
        validation_score=validation_score,
        normalization_success=normalization_success,
        cross_source_agreement=cross_source_agreement,
    )


def extract_emails_from_text(text: str) -> list[str]:
    """Extract email addresses from free text."""
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    return list(dict.fromkeys(re.findall(pattern, text)))


def extract_phones_from_text(text: str) -> list[str]:
    """Extract phone numbers from free text."""
    patterns = [
        r"\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
        r"\+?\d{1,3}[-.\s]?\d{2,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
    ]
    phones: list[str] = []
    for pattern in patterns:
        phones.extend(re.findall(pattern, text))
    return list(dict.fromkeys(phones))


def extract_urls_from_text(text: str) -> list[str]:
    """Extract URLs from free text."""
    pattern = r"https?://[^\s<>\"']+"
    return list(dict.fromkeys(re.findall(pattern, text)))
