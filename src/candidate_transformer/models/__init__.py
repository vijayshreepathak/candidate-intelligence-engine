"""Core domain models for the candidate transformation pipeline."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SourceType(str, Enum):
    """Supported data source types."""

    ATS_JSON = "ats_json"
    RECRUITER_CSV = "recruiter_csv"
    GITHUB_API = "github_api"
    RESUME_PDF = "resume_pdf"
    RECRUITER_NOTES = "recruiter_notes"


class MergeStrategy(str, Enum):
    """Field merge strategies."""

    HIGHEST_CONFIDENCE = "highest_confidence"
    HIGHEST_SOURCE_PRIORITY = "highest_source_priority"
    UNION = "union"
    MERGE_TIMELINE = "merge_timeline"
    MERGE_INSTITUTIONS = "merge_institutions"
    LONGEST_STRING = "longest_string"
    MOST_RECENT = "most_recent"


class MissingStrategy(str, Enum):
    """Behavior when a projected field is missing."""

    NULL = "null"
    OMIT = "omit"
    ERROR = "error"


class SourceMetadata(BaseModel):
    """Metadata about a data source."""

    source_type: SourceType
    source_id: str
    connector: str
    file_path: str | None = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    weight: float = Field(ge=0.0, le=1.0, default=0.5)
    raw_record_count: int = 0


class FieldConfidence(BaseModel):
    """Explainable confidence for a single field value."""

    score: float = Field(ge=0.0, le=1.0)
    reason: str
    contributing_sources: list[str] = Field(default_factory=list)
    validation_score: float = Field(ge=0.0, le=1.0, default=1.0)
    normalization_success: bool = True
    cross_source_agreement: float = Field(ge=0.0, le=1.0, default=0.0)


class ProvenanceRecord(BaseModel):
    """Audit trail entry for a field transformation."""

    field: str
    value: Any
    source: str
    connector: str
    method: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    transformation_chain: list[str] = Field(default_factory=list)


class Location(BaseModel):
    """Normalized geographic location."""

    city: str | None = None
    region: str | None = None
    country_code: str | None = None
    raw: str | None = None


class CanonicalSkill(BaseModel):
    """Canonical skill with provenance."""

    name: str
    canonical_name: str
    confidence: FieldConfidence
    sources: list[str] = Field(default_factory=list)


class CanonicalExperience(BaseModel):
    """Canonical work experience entry."""

    company: str
    title: str
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    description: str | None = None
    confidence: FieldConfidence | None = None
    sources: list[str] = Field(default_factory=list)


class CanonicalEducation(BaseModel):
    """Canonical education entry."""

    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    confidence: FieldConfidence | None = None
    sources: list[str] = Field(default_factory=list)


class CanonicalCandidate(BaseModel):
    """Unified canonical candidate profile — single source of truth."""

    candidate_id: str
    full_name: str | None = None
    emails: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    location: Location | None = None
    links: dict[str, str] = Field(default_factory=dict)
    headline: str | None = None
    years_experience: float | None = None
    skills: list[CanonicalSkill] = Field(default_factory=list)
    experience: list[CanonicalExperience] = Field(default_factory=list)
    education: list[CanonicalEducation] = Field(default_factory=list)
    provenance: list[ProvenanceRecord] = Field(default_factory=list)
    field_confidences: dict[str, FieldConfidence] = Field(default_factory=dict)
    overall_confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    source_records: list[str] = Field(default_factory=list)

    @field_validator("candidate_id")
    @classmethod
    def validate_candidate_id(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("candidate_id cannot be empty")
        return v.strip()


class ExtractedField(BaseModel):
    """A single extracted field with metadata."""

    name: str
    value: Any
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    raw_value: Any = None
    warnings: list[str] = Field(default_factory=list)


class ExtractedCandidate(BaseModel):
    """Raw extracted candidate from a single source."""

    source_metadata: SourceMetadata
    fields: dict[str, ExtractedField] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    extraction_method: str = "default"


class ExtractionResult(BaseModel):
    """Result from a source connector extraction."""

    candidates: list[ExtractedCandidate] = Field(default_factory=list)
    metadata: SourceMetadata
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    duration_ms: float = 0.0


class NormalizationResult(BaseModel):
    """Result of normalizing a single field value."""

    field: str
    original_value: Any
    normalized_value: Any
    success: bool
    normalizer: str
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MergeDecision(BaseModel):
    """Explainable merge decision for a field."""

    field: str
    strategy: MergeStrategy
    winner_source: str | None = None
    winner_value: Any = None
    candidates_considered: list[dict[str, Any]] = Field(default_factory=list)
    reason: str = ""
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    merge_summary: dict[str, Any] | None = None
    merged_result: dict[str, Any] | None = None
    skill_details: list[dict[str, Any]] | None = None


class IdentityMatch(BaseModel):
    """Result of identity resolution between candidates."""

    candidate_ids: list[str]
    match_score: float = Field(ge=0.0, le=1.0)
    match_reasons: list[str] = Field(default_factory=list)
    matched_fields: list[str] = Field(default_factory=list)


class ProjectionFieldConfig(BaseModel):
    """Configuration for a single projected output field."""

    name: str
    from_path: str = Field(alias="from")
    type: str = "string"
    normalize: str | None = None
    on_missing: MissingStrategy = MissingStrategy.NULL
    transform: str | None = None
    include_confidence: bool = False
    include_provenance: bool = False

    model_config = {"populate_by_name": True}


class ProjectionConfig(BaseModel):
    """Runtime projection configuration."""

    version: str = "1.0"
    source_weights: dict[str, float] = Field(default_factory=dict)
    fields: list[ProjectionFieldConfig] = Field(default_factory=list)
    include_overall_confidence: bool = True
    include_provenance: bool = True
    include_merge_report: bool = False
    on_missing_default: MissingStrategy = MissingStrategy.NULL


class ProjectionResult(BaseModel):
    """Result of projecting a canonical candidate to output."""

    data: dict[str, Any]
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    fields_projected: int = 0
    fields_omitted: int = 0
    fields_nulled: int = 0


class ValidationResult(BaseModel):
    """Structured validation result."""

    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    validated_fields: int = 0


class PipelineSummary(BaseModel):
    """Execution summary for observability."""

    processed: int = 0
    skipped: int = 0
    failed: int = 0
    warnings: int = 0
    average_confidence: float = 0.0
    duration_ms: float = 0.0
    normalization_count: int = 0
    merge_decisions: list[MergeDecision] = Field(default_factory=list)
    sources_processed: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class MergePolicyField(BaseModel):
    """Merge policy for a single field."""

    strategy: MergeStrategy
    tie_breaker: str = "source_priority"
    confidence_aggregation: str = "max"


class MergePolicy(BaseModel):
    """Configurable merge policy for all fields."""

    fields: dict[str, MergePolicyField] = Field(default_factory=dict)
    default_strategy: MergeStrategy = MergeStrategy.HIGHEST_CONFIDENCE
    source_weights: dict[str, float] = Field(default_factory=dict)
