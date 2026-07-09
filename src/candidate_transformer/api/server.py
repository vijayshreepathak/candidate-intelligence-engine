"""FastAPI REST API for the transformation engine."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from candidate_transformer.explain.field_mapper import build_explain_response
from candidate_transformer.connectors.registry import get_default_registry
from candidate_transformer.core.pipeline import TransformationPipeline
from candidate_transformer.identity.resolver import IdentityResolutionEngine
from candidate_transformer.mergers.engine import MergeEngine
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from candidate_transformer.projection.engine import ProjectionEngine
from candidate_transformer.utils import load_json_file
from candidate_transformer.validators.engine import ValidationEngine

PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXAMPLES_DIR = PROJECT_ROOT / "examples"
INPUTS_DIR = EXAMPLES_DIR / "sample_inputs"
CONFIGS_DIR = EXAMPLES_DIR / "configs"

app = FastAPI(
    title="Candidate Intelligence Transformation Engine",
    description="Production-grade multi-source candidate profile transformer API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PIPELINE_STAGES = [
    "Input Sources",
    "Source Connectors",
    "Extraction Layer",
    "Canonicalization Engine",
    "Normalization Engine",
    "Identity Resolution Engine",
    "Merge Engine",
    "Confidence Engine",
    "Provenance Engine",
    "Projection Engine",
    "Validation Engine",
    "Output",
]


class RunRequest(BaseModel):
    config: str = "default.json"
    inputs: list[str] | None = None


class ExplainRequest(BaseModel):
    config: str = "default.json"
    inputs: list[str] | None = None
    field: str = "primary_email"


class InspectRequest(BaseModel):
    filename: str


class ValidateRequest(BaseModel):
    config: str = "default.json"


class BenchmarkRequest(BaseModel):
    config: str = "default.json"
    inputs: list[str] | None = None
    iterations: int = Field(default=3, ge=1, le=10)


class InputFileInfo(BaseModel):
    name: str
    size: int
    connector: str
    source_type: str


def _load_config(config_name: str) -> ProjectionConfig:
    config_path = CONFIGS_DIR / config_name
    if not config_path.exists():
        raise HTTPException(status_code=404, detail=f"Config not found: {config_name}")
    raw = load_json_file(config_path)
    fields = [ProjectionFieldConfig(**f) for f in raw.get("fields", [])]
    return ProjectionConfig(
        version=raw.get("version", "1.0"),
        source_weights=raw.get("source_weights", {}),
        fields=fields,
        include_overall_confidence=raw.get("include_overall_confidence", True),
        include_provenance=raw.get("include_provenance", True),
        include_merge_report=raw.get("include_merge_report", False),
        on_missing_default=raw.get("on_missing_default", "null"),
    )


def _resolve_inputs(filenames: list[str] | None) -> list[Path]:
    if not filenames:
        extensions = {".csv", ".json", ".pdf", ".txt", ".md", ".notes"}
        return sorted(p for p in INPUTS_DIR.iterdir() if p.suffix.lower() in extensions)
    paths = []
    for name in filenames:
        path = INPUTS_DIR / name
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"Input not found: {name}")
        paths.append(path)
    return paths


def _serialize_summary(summary: Any) -> dict[str, Any]:
    return {
        "processed": summary.processed,
        "skipped": summary.skipped,
        "failed": summary.failed,
        "warnings": summary.warnings,
        "average_confidence": summary.average_confidence,
        "duration_ms": summary.duration_ms,
        "normalization_count": summary.normalization_count,
        "sources_processed": summary.sources_processed,
        "errors": summary.errors,
        "merge_decisions": [
            {
                "field": d.field,
                "strategy": d.strategy.value,
                "winner_source": d.winner_source,
                "winner_value": d.winner_value,
                "reason": d.reason,
                "confidence": d.confidence,
                "candidates_considered": d.candidates_considered,
                "merge_summary": d.merge_summary,
                "merged_result": d.merged_result,
                "skill_details": d.skill_details,
            }
            for d in summary.merge_decisions
        ],
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "candidate-transformer"}


@app.get("/api/configs")
def list_configs() -> list[dict[str, str]]:
    return [
        {"name": p.name, "path": str(p.relative_to(PROJECT_ROOT))}
        for p in sorted(CONFIGS_DIR.glob("*.json"))
    ]


@app.get("/api/configs/{config_name}")
def get_config(config_name: str) -> dict[str, Any]:
    config_path = CONFIGS_DIR / config_name
    if not config_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")
    return load_json_file(config_path)


@app.get("/api/inputs", response_model=list[InputFileInfo])
def list_inputs() -> list[InputFileInfo]:
    registry = get_default_registry()
    inputs: list[InputFileInfo] = []
    for p in sorted(INPUTS_DIR.iterdir()):
        if p.is_file():
            connector = registry.detect(p)
            inputs.append(InputFileInfo(
                name=p.name,
                size=p.stat().st_size,
                connector=connector.connector_name if connector else "unknown",
                source_type=connector.source_type.value if connector else "unknown",
            ))
    return inputs


@app.post("/api/run")
def run_pipeline(req: RunRequest) -> dict[str, Any]:
    config = _load_config(req.config)
    input_paths = _resolve_inputs(req.inputs)
    pipeline = TransformationPipeline(config)
    start = time.perf_counter()
    results = pipeline.run(input_paths)
    duration = (time.perf_counter() - start) * 1000
    summary = pipeline.get_summary()
    summary.duration_ms = duration
    return {
        "results": results,
        "summary": _serialize_summary(summary),
        "config": req.config,
        "inputs": [p.name for p in input_paths],
    }


@app.post("/api/explain")
def explain_field(req: ExplainRequest) -> dict[str, Any]:
    config = _load_config(req.config)
    input_paths = _resolve_inputs(req.inputs)
    pipeline = TransformationPipeline(config)
    results = pipeline.run(input_paths)
    if not results:
        raise HTTPException(status_code=400, detail="No results produced")
    result = results[0]
    summary = pipeline.get_summary()
    merge_decisions = _serialize_summary(summary)["merge_decisions"]
    explain_data = build_explain_response(
        req.field,
        result,
        merge_decisions,
        config_fields=config.fields,
        source_weights=config.source_weights,
    )
    explain_data["explanation"] = pipeline.explain(result, req.field, config)
    return explain_data


@app.get("/api/visualize")
def visualize_pipeline(config: str = "default.json", inputs: str | None = None) -> dict[str, Any]:
    projection_config = _load_config(config)
    filenames = inputs.split(",") if inputs else None
    input_paths = _resolve_inputs(filenames)
    pipeline = TransformationPipeline(projection_config)
    start = time.perf_counter()
    results = pipeline.run(input_paths)
    duration = (time.perf_counter() - start) * 1000
    summary = pipeline.get_summary()
    return {
        "stages": PIPELINE_STAGES,
        "timeline": [
            {"stage": "Extraction", "status": "ok", "details": f"{len(summary.sources_processed)} sources"},
            {"stage": "Identity Resolution", "status": "ok", "details": f"{summary.processed} candidate(s)"},
            {"stage": "Merge", "status": "ok", "details": f"{len(summary.merge_decisions)} decisions"},
            {"stage": "Normalization", "status": "ok", "details": f"{summary.normalization_count} operations"},
            {"stage": "Projection", "status": "ok", "details": f"{len(results[0]) if results else 0} fields"},
            {"stage": "Validation", "status": "ok", "details": f"{summary.warnings} warnings"},
            {"stage": "Total", "status": "ok", "details": f"{duration:.1f}ms"},
        ],
        "merge_decisions": _serialize_summary(summary)["merge_decisions"],
        "summary": _serialize_summary(summary),
        "result_preview": results[0] if results else {},
    }


@app.post("/api/benchmark")
def benchmark_pipeline(req: BenchmarkRequest) -> dict[str, Any]:
    config = _load_config(req.config)
    input_paths = _resolve_inputs(req.inputs)
    times: list[float] = []
    for _ in range(req.iterations):
        pipeline = TransformationPipeline(config)
        start = time.perf_counter()
        pipeline.run(input_paths)
        times.append((time.perf_counter() - start) * 1000)
    return {
        "iterations": req.iterations,
        "input_count": len(input_paths),
        "min_ms": min(times),
        "max_ms": max(times),
        "avg_ms": sum(times) / len(times),
        "total_ms": sum(times),
        "times": times,
    }


@app.post("/api/inspect")
def inspect_source(req: InspectRequest) -> dict[str, Any]:
    path = INPUTS_DIR / req.filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {req.filename}")
    registry = get_default_registry()
    connector = registry.detect(path)
    if not connector:
        raise HTTPException(status_code=400, detail="No connector for this file type")
    raw = connector.load(path)
    errors = connector.validate(raw)
    result = connector.extract(raw, source_path=path)
    fields = []
    for candidate in result.candidates:
        for name, field in candidate.fields.items():
            val = str(field.value)
            if len(val) > 200:
                val = val[:197] + "..."
            fields.append({
                "name": name,
                "value": val,
                "confidence": field.confidence,
            })
    return {
        "filename": req.filename,
        "connector": connector.connector_name,
        "source_type": connector.source_type.value,
        "validation_errors": errors,
        "candidate_count": len(result.candidates),
        "fields": fields,
        "warnings": result.warnings,
        "duration_ms": result.duration_ms,
    }


@app.post("/api/validate")
def validate_config(req: ValidateRequest) -> dict[str, Any]:
    config = _load_config(req.config)
    engine = ValidationEngine()
    result = engine.validate_config(config)
    checks = engine.validate_config_checklist(config)
    passed = sum(1 for c in checks if c["passed"])
    return {
        "valid": result.valid and passed == len(checks),
        "errors": result.errors,
        "warnings": result.warnings,
        "validated_fields": result.validated_fields,
        "config": req.config,
        "checks": checks,
        "checks_passed": passed,
        "checks_total": len(checks),
    }


@app.get("/api/diff")
def diff_output(config: str = "default.json", inputs: str | None = None) -> dict[str, Any]:
    projection_config = _load_config(config)
    filenames = inputs.split(",") if inputs else None
    input_paths = _resolve_inputs(filenames)
    pipeline = TransformationPipeline(projection_config)
    extractions = pipeline._extract_all(input_paths)
    groups = IdentityResolutionEngine().resolve(extractions)
    if not groups:
        raise HTTPException(status_code=400, detail="No candidates extracted")
    merge_engine = MergeEngine()
    canonical = merge_engine.merge(groups[0])
    projected = ProjectionEngine(projection_config).project(canonical)
    canonical_keys = set(canonical.model_dump().keys())
    projected_keys = set(projected.data.keys())
    diff = []
    for key in sorted(canonical_keys | projected_keys):
        if key in canonical_keys and key in projected_keys:
            status = "mapped"
        elif key in projected_keys:
            status = "added"
        else:
            status = "dropped"
        diff.append({
            "field": key,
            "in_canonical": key in canonical_keys,
            "in_projected": key in projected_keys,
            "status": status,
        })
    return {"diff": diff, "canonical_field_count": len(canonical_keys), "projected_field_count": len(projected_keys)}


def main() -> None:
    import uvicorn
    uvicorn.run("candidate_transformer.api.server:app", host="0.0.0.0", port=8000, reload=True)
