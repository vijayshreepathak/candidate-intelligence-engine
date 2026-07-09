# Architecture

## Candidate Intelligence Transformation Engine

```
Input Sources
      │
      ▼
Source Connectors          ← Plugin architecture (1 file = 1 connector)
      │
      ▼
Extraction Layer           ← Returns ExtractedCandidate (never raw JSON)
      │
      ▼
Canonicalization Engine    ← Maps to internal field names
      │
      ▼
Normalization Engine       ← Registry-based (email, phone, skills, dates...)
      │
      ▼
Identity Resolution Engine ← Email, phone, GitHub, LinkedIn, name matching
      │
      ▼
Merge Engine               ← Policy-driven (union, highest confidence, timeline)
      │
      ▼
Confidence Engine          ← Explainable scoring formula
      │
      ▼
Provenance Engine          ← Full audit trail per field
      │
      ▼
Projection Engine          ← Runtime JSON config (no code changes)
      │
      ▼
Validation Engine          ← Schema + model validation
      │
      ▼
Output (deterministic JSON)
```

## Layer Responsibilities

| Layer | Responsibility | Key Interface |
|-------|---------------|---------------|
| Connectors | Load, validate, extract from sources | `SourceConnector` |
| Normalizers | Field-level format standardization | `BaseNormalizer` + `NormalizerRegistry` |
| Identity | Group extractions by candidate | `IdentityResolutionEngine` |
| Merge | Combine multi-source data with policies | `MergeEngine` + `MergePolicy` |
| Confidence | Explainable field/profile scoring | `ConfidenceEngine` |
| Provenance | Audit trail for every transformation | `ProvenanceEngine` |
| Projection | Config-driven output shaping | `ProjectionEngine` + `ProjectionConfig` |
| Validation | Schema and data integrity checks | `ValidationEngine` |
| Pipeline | Orchestrates all layers | `TransformationPipeline` |

## Data Flow

1. **Ingestion**: Files/API responses loaded by type-specific connectors
2. **Extraction**: Each connector produces `ExtractedCandidate` with typed fields
3. **Identity Resolution**: Extractions grouped by email/phone/GitHub/name similarity
4. **Merge**: Per-field merge strategies applied with source priority weights
5. **Normalization**: All values normalized through registry (E.164, skill synonyms, etc.)
6. **Confidence**: Each field scored with explainable formula
7. **Provenance**: Every value tracked from source through transformation chain
8. **Projection**: Runtime config selects/renames/transforms fields for output
9. **Validation**: Output validated against schema before delivery

## Key Design Properties

- **Deterministic**: Same inputs always produce identical output
- **Explainable**: Every field value traceable to source and merge decision
- **Extensible**: New connectors require only one file implementing `SourceConnector`
- **Configurable**: Output shape controlled by JSON config, no code changes
- **Resilient**: Recoverable errors don't halt pipeline; malformed inputs handled gracefully

## Source Priority Weights (Configurable)

| Source | Default Weight |
|--------|---------------|
| ATS JSON | 0.95 |
| Recruiter CSV | 0.90 |
| GitHub API | 0.82 |
| Resume PDF | 0.78 |
| Recruiter Notes | 0.55 |

## Merge Strategies

| Field Type | Strategy | Rationale |
|-----------|----------|-----------|
| emails | union | Collect all valid emails |
| phones | highest confidence | One primary phone in E.164 |
| skills | union + canonicalize | Deduplicate with synonym mapping |
| full_name | highest source priority | ATS most authoritative for identity |
| experience | merge timeline | Combine non-overlapping entries |
| education | merge institutions | Deduplicate by institution name |
| headline | highest source priority | ATS summary preferred |
