"""Pipeline orchestrator — coordinates all transformation layers."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from candidate_transformer.explain.field_mapper import resolve_canonical_field
from candidate_transformer.confidence.engine import ConfidenceEngine
from candidate_transformer.connectors.registry import ConnectorRegistry, get_default_registry
from candidate_transformer.exceptions import ConnectorError, RecoverableError
from candidate_transformer.identity.resolver import IdentityResolutionEngine
from candidate_transformer.logging import get_logger
from candidate_transformer.mergers.engine import MergeEngine
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractionResult,
    MergePolicy,
    PipelineSummary,
    ProjectionConfig,
)
from candidate_transformer.projection.engine import ProjectionEngine
from candidate_transformer.provenance.engine import ProvenanceEngine
from candidate_transformer.validators.engine import ValidationEngine

logger = get_logger("pipeline")


class TransformationPipeline:
    """Orchestrates the full candidate transformation pipeline.

    Input Sources → Connectors → Extraction → Canonicalization →
    Normalization → Identity Resolution → Merge → Confidence →
    Provenance → Projection → Validation → Output
    """

    def __init__(
        self,
        config: ProjectionConfig,
        *,
        connector_registry: ConnectorRegistry | None = None,
        merge_policy: MergePolicy | None = None,
        parallel: bool = True,
    ) -> None:
        self.config = config
        self.connectors = connector_registry or get_default_registry()
        self.merge_policy = merge_policy or MergePolicy(
            source_weights=config.source_weights,
        )
        self.parallel = parallel

        self.identity_engine = IdentityResolutionEngine()
        self.confidence_engine = ConfidenceEngine()
        self.validation_engine = ValidationEngine()
        self.summary = PipelineSummary()

    def run(
        self,
        input_paths: list[Path],
        *,
        output_path: Path | None = None,
    ) -> list[dict[str, Any]]:
        """Execute the full transformation pipeline."""
        start = time.perf_counter()
        self.summary = PipelineSummary()

        logger.info("pipeline_start", input_count=len(input_paths))

        extractions = self._extract_all(input_paths)
        identity_groups = self.identity_engine.resolve(extractions)

        results: list[dict[str, Any]] = []

        for group in identity_groups:
            try:
                result = self._process_group(group)
                results.append(result)
                self.summary.processed += 1
            except RecoverableError as e:
                logger.warning("candidate_failed", error=str(e))
                self.summary.failed += 1
                self.summary.errors.append(str(e))
            except Exception as e:
                logger.error("candidate_fatal", error=str(e))
                self.summary.failed += 1
                self.summary.errors.append(str(e))

        self.summary.duration_ms = (time.perf_counter() - start) * 1000

        if results:
            confidences = [r.get("overall_confidence", 0) for r in results]
            self.summary.average_confidence = sum(confidences) / len(confidences)

        if output_path:
            from candidate_transformer.utils import save_json_file

            output_data = results[0] if len(results) == 1 else {"candidates": results}
            save_json_file(output_path, output_data)

        logger.info(
            "pipeline_complete",
            processed=self.summary.processed,
            failed=self.summary.failed,
            duration_ms=self.summary.duration_ms,
        )

        return results

    def _extract_all(self, input_paths: list[Path]) -> list[list[ExtractedCandidate]]:
        """Extract candidates from all input sources."""
        all_extractions: list[ExtractionResult] = []

        if self.parallel and len(input_paths) > 1:
            with ThreadPoolExecutor(max_workers=min(4, len(input_paths))) as executor:
                futures = {
                    executor.submit(self._extract_source, path): path
                    for path in input_paths
                }
                for future in as_completed(futures):
                    try:
                        result = future.result()
                        all_extractions.append(result)
                    except ConnectorError as e:
                        logger.warning("extraction_failed", error=str(e))
                        self.summary.warnings += 1
        else:
            for path in input_paths:
                try:
                    result = self._extract_source(path)
                    all_extractions.append(result)
                except ConnectorError as e:
                    logger.warning("extraction_failed", path=str(path), error=str(e))
                    self.summary.warnings += 1

        for ext in all_extractions:
            self.summary.sources_processed.append(ext.metadata.source_type.value)

        return [ext.candidates for ext in all_extractions]

    def _extract_source(self, path: Path) -> ExtractionResult:
        """Extract from a single source file."""
        start = time.perf_counter()

        connector = self.connectors.detect(path)
        if connector is None:
            raise ConnectorError(f"No connector found for: {path}")

        logger.info("extracting", path=str(path), connector=connector.connector_name)

        raw_data = connector.load(path)
        validation_errors = connector.validate(raw_data)
        if validation_errors:
            for err in validation_errors:
                logger.warning("validation_warning", error=err)
                self.summary.warnings += 1

        result = connector.extract(raw_data, source_path=path)
        result.duration_ms = (time.perf_counter() - start) * 1000

        logger.info(
            "extraction_complete",
            connector=connector.connector_name,
            candidates=len(result.candidates),
            duration_ms=result.duration_ms,
        )

        return result

    def _process_group(self, group: list[ExtractedCandidate]) -> dict[str, Any]:
        """Process a group of extractions for one candidate."""
        provenance = ProvenanceEngine()
        merge_engine = MergeEngine(
            policy=self.merge_policy,
            provenance_engine=provenance,
        )

        canonical = merge_engine.merge(group)
        self.summary.merge_decisions.extend(merge_engine.decisions)
        self.summary.normalization_count += provenance_engine_count(provenance)

        overall = self.confidence_engine.compute_overall_confidence(canonical)
        canonical.overall_confidence = overall.score

        validation = self.validation_engine.validate_canonical(canonical)
        if validation.warnings:
            self.summary.warnings += len(validation.warnings)

        projection_engine = ProjectionEngine(self.config)
        projected = projection_engine.project(canonical)

        output_validation = self.validation_engine.validate_projection(projected)
        if not output_validation.valid:
            self.summary.warnings += len(output_validation.errors)

        data_validation = self.validation_engine.validate_output_data(projected.data)
        if data_validation.warnings:
            self.summary.warnings += len(data_validation.warnings)
        if not data_validation.valid:
            self.summary.warnings += len(data_validation.errors)

        return projected.data

    def get_summary(self) -> PipelineSummary:
        """Get pipeline execution summary."""
        return self.summary

    def explain(self, result: dict[str, Any], field: str, config: ProjectionConfig | None = None) -> str:
        """Explain why a field has its value."""
        canonical_field = resolve_canonical_field(
            field,
            config.fields if config else None,
        )
        provenance = result.get("provenance", [])
        field_prov = [
            p for p in provenance
            if p.get("field") == field or p.get("field") == canonical_field
        ]

        if not field_prov:
            return f"No provenance data for field: {field} (canonical: {canonical_field})"

        lines = [f"Field: {field}", f"Value: {result.get(field, 'N/A')}", ""]
        for p in field_prov:
            lines.append(f"  Source: {p.get('source')}")
            lines.append(f"  Method: {p.get('method')}")
            lines.append(f"  Field Confidence: {p.get('confidence', 0):.2f}")
            chain = p.get("pipeline_chain") or p.get("chain") or []
            if chain:
                lines.append(f"  Chain: {' → '.join(chain)}")
            norm_steps = p.get("normalization_steps") or []
            if norm_steps:
                lines.append(f"  Normalization: {', '.join(norm_steps)}")
            lines.append("")

        return "\n".join(lines)


def provenance_engine_count(provenance: ProvenanceEngine) -> int:
    """Count provenance records."""
    return len(provenance.get_all_records())
