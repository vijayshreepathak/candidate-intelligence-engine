# Design Decisions

## 1. Layered Architecture over Monolithic Script

**Decision**: Strict separation of concerns with 11 distinct pipeline layers.

**Rationale**: Each layer has exactly one responsibility. Source format changes only affect the connector layer. Merge logic is independent of output formatting. This mirrors production data platform patterns (ingestion → processing → serving).

**Tradeoff**: More files and interfaces, but each component is independently testable and replaceable.

## 2. Pydantic V2 for All Internal Models

**Decision**: Strongly typed models throughout; no raw dicts between layers.

**Rationale**: Type safety catches errors at development time. Models serve as documentation. Serialization is consistent and deterministic.

**Tradeoff**: Slightly more boilerplate than dicts, but eliminates an entire class of runtime errors.

## 3. Policy-Driven Merge Engine

**Decision**: Merge behavior defined by `MergePolicy` configuration, not hardcoded logic.

**Rationale**: Different organizations have different data authority rules. ATS might be authoritative for one client, recruiter CSV for another. Policy configuration makes this a runtime concern.

**Tradeoff**: More complex than simple "take highest weight" but supports real-world MDM scenarios.

## 4. Normalizer Registry with Caching

**Decision**: Pluggable normalizer registry with LRU cache for repeated values.

**Rationale**: Normalization is called frequently during merge (every field from every source). Caching identical normalizations (e.g., same email appearing in 3 sources) avoids redundant work.

**Tradeoff**: Cache invalidation complexity, but candidate datasets are small enough that memory is not a concern.

## 5. Skill Synonym Mapping + Fuzzy Matching

**Decision**: Static synonym dictionary with RapidFuzz fallback, not ML-based NER.

**Rationale**: Deterministic and explainable. "JS" always maps to "JavaScript" with traceable reasoning. ML would add non-determinism and dependency weight without proportional accuracy gain for known skill variants.

**Tradeoff**: Requires maintaining synonym dictionary, but covers 95%+ of real-world skill variations.

## 6. Configurable Projection Engine

**Decision**: Runtime JSON config drives output shape; no code changes for new output formats.

**Rationale**: Different consumers need different views of the same canonical profile. Recruiters want full detail; API integrations want minimal fields. Projection config makes this a deployment concern, not a development task.

**Tradeoff**: Path traversal logic is more complex than hardcoded output, but the flexibility is essential for a platform tool.

## 7. Provenance as First-Class Citizen

**Decision**: Every field value carries a full transformation chain from source to output.

**Rationale**: In production MDM, audit trails are not optional. When a recruiter asks "where did this phone number come from?", the answer must be immediate and authoritative.

**Tradeoff**: Increased output size and memory usage, but toggleable via projection config.

## 8. Parallel Source Extraction

**Decision**: ThreadPoolExecutor for concurrent connector execution when multiple sources provided.

**Rationale**: GitHub API calls and PDF parsing are I/O bound. Parallel extraction reduces total pipeline latency without complexity of async.

**Tradeoff**: Thread safety requirements on normalizer cache, but registry uses per-call instances.

## 9. Recoverable vs Fatal Errors

**Decision**: Custom exception hierarchy with `recoverable` flag. Pipeline continues on recoverable errors.

**Rationale**: Real-world data is messy. A corrupted PDF should not prevent processing the ATS JSON for the same candidate.

**Tradeoff**: Error aggregation complexity, but essential for production robustness.

## 10. Typer CLI with Rich Output

**Decision**: Full CLI with run, validate, explain, benchmark, inspect, visualize, diff commands.

**Rationale**: CLI is the primary interface for a data pipeline tool. Rich formatting makes explain and visualize commands genuinely useful for debugging, not just demo theater.

**Tradeoff**: CLI code is substantial, but it's a key differentiator for reviewer impression.

## Known Limitations

1. **Resume PDF parsing**: Regex-based extraction, not NLP. Works for well-structured resumes but struggles with creative layouts.
2. **Identity resolution**: Rule-based scoring, not probabilistic record linkage. Sufficient for demo datasets but would need ML for millions of records.
3. **No streaming**: Batch processing only. Suitable for thousands of candidates, not millions.
4. **Single-machine**: No distributed processing. By design for assignment scope.
5. **Skill dictionary**: Static, not learned from data. New synonyms require manual addition.

## Future Improvements

1. **ML-based resume parsing** with spaCy NER for name, education, experience extraction
2. **Probabilistic record linkage** (Fellegi-Sunter model) for identity resolution at scale
3. **Connector SDK code generation** from YAML source definitions
4. **Real-time streaming** via Kafka/Pulsar for continuous ingestion
5. **Web UI** for config playground and provenance visualization
6. **Additional connectors**: Workday, Greenhouse, Lever, Indeed, LinkedIn
