"""Typer CLI for the candidate transformation engine."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from candidate_transformer.core.pipeline import TransformationPipeline
from candidate_transformer.logging import configure_logging, get_logger
from candidate_transformer.models import ProjectionConfig, ProjectionFieldConfig
from candidate_transformer.utils import load_json_file
from candidate_transformer.validators.engine import ValidationEngine

app = typer.Typer(
    name="transform",
    help="Candidate Intelligence Transformation Engine",
    add_completion=False,
)
console = Console()
logger = get_logger("cli")


def _load_config(config_path: Path) -> ProjectionConfig:
    """Load projection config from JSON file."""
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


def _discover_inputs(inputs: Path) -> list[Path]:
    """Discover input files from directory or single file."""
    if inputs.is_file():
        return [inputs]
    if inputs.is_dir():
        extensions = {".csv", ".json", ".pdf", ".txt", ".md", ".notes"}
        return sorted(p for p in inputs.iterdir() if p.suffix.lower() in extensions)
    raise typer.BadParameter(f"Input path not found: {inputs}")


@app.command("run")
def run_pipeline(
    inputs: Annotated[Path, typer.Option("--inputs", "-i", help="Input file or directory")],
    config: Annotated[Path, typer.Option("--config", "-c", help="Projection config JSON")],
    output: Annotated[Path | None, typer.Option("--output", "-o", help="Output JSON file")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Verbose logging")] = False,
) -> None:
    """Run the full transformation pipeline."""
    configure_logging(verbose=verbose)

    if not config.exists():
        console.print(f"[red]Config not found: {config}[/red]")
        raise typer.Exit(1)

    input_paths = _discover_inputs(inputs)
    if not input_paths:
        console.print("[yellow]No input files found[/yellow]")
        raise typer.Exit(1)

    console.print(Panel(
        f"[bold]Candidate Intelligence Transformation Engine[/bold]\n"
        f"Inputs: {len(input_paths)} files\n"
        f"Config: {config.name}",
        title="Pipeline",
        border_style="blue",
    ))

    projection_config = _load_config(config)
    pipeline = TransformationPipeline(projection_config)
    results = pipeline.run(input_paths, output_path=output)

    summary = pipeline.get_summary()
    _print_summary(summary)

    if output:
        console.print(f"\n[green]Output written to: {output}[/green]")
    else:
        console.print_json(json.dumps(results[0] if len(results) == 1 else results, indent=2, default=str))


@app.command("validate")
def validate_config(
    config: Annotated[Path, typer.Option("--config", "-c", help="Config to validate")],
) -> None:
    """Validate a projection configuration."""
    if not config.exists():
        console.print(f"[red]Config not found: {config}[/red]")
        raise typer.Exit(1)

    projection_config = _load_config(config)
    engine = ValidationEngine()
    result = engine.validate_config(projection_config)

    if result.valid:
        console.print(f"[green]Config valid[/green] ({result.validated_fields} fields)")
    else:
        console.print("[red]Config invalid[/red]")
        for err in result.errors:
            console.print(f"  [red]ERROR:[/red] {err}")

    for warn in result.warnings:
        console.print(f"  [yellow]WARN:[/yellow] {warn}")

    raise typer.Exit(0 if result.valid else 1)


@app.command("explain")
def explain_field(
    inputs: Annotated[Path, typer.Option("--inputs", "-i")],
    config: Annotated[Path, typer.Option("--config", "-c")],
    field: Annotated[str, typer.Option("--field", "-f", help="Field to explain")],
) -> None:
    """Explain why a field has its value — provenance tree."""
    input_paths = _discover_inputs(inputs)
    projection_config = _load_config(config)
    pipeline = TransformationPipeline(projection_config)
    results = pipeline.run(input_paths)

    if not results:
        console.print("[red]No results produced[/red]")
        raise typer.Exit(1)

    result = results[0]
    explanation = pipeline.explain(result, field)

    tree = Tree(f"[bold cyan]{field}[/bold cyan] = {result.get(field, 'N/A')}")

    provenance = result.get("provenance", [])
    field_prov = [p for p in provenance if p.get("field") == field]

    for p in field_prov:
        source_branch = tree.add(f"[green]Source: {p.get('source')}[/green]")
        source_branch.add(f"Method: {p.get('method')}")
        source_branch.add(f"Confidence: {p.get('confidence', 0):.2f}")
        if p.get("chain"):
            chain_branch = source_branch.add("Transformation Chain")
            for step in p["chain"]:
                chain_branch.add(step)

    console.print(tree)
    console.print()
    console.print(Panel(explanation, title="Explanation", border_style="cyan"))


@app.command("benchmark")
def benchmark_pipeline(
    inputs: Annotated[Path, typer.Option("--inputs", "-i")],
    config: Annotated[Path, typer.Option("--config", "-c")],
    iterations: Annotated[int, typer.Option("--iterations", "-n", help="Number of iterations")] = 3,
) -> None:
    """Benchmark pipeline performance."""
    input_paths = _discover_inputs(inputs)
    projection_config = _load_config(config)

    times: list[float] = []
    for i in range(iterations):
        pipeline = TransformationPipeline(projection_config)
        start = time.perf_counter()
        pipeline.run(input_paths)
        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

    table = Table(title="Benchmark Results")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Iterations", str(iterations))
    table.add_row("Input Files", str(len(input_paths)))
    table.add_row("Min (ms)", f"{min(times):.1f}")
    table.add_row("Max (ms)", f"{max(times):.1f}")
    table.add_row("Avg (ms)", f"{sum(times) / len(times):.1f}")
    table.add_row("Total (ms)", f"{sum(times):.1f}")

    console.print(table)


@app.command("inspect")
def inspect_source(
    input_file: Annotated[Path, typer.Option("--input", help="Single input file to inspect")],
) -> None:
    """Inspect a single source file extraction."""
    from candidate_transformer.connectors.registry import get_default_registry

    registry = get_default_registry()
    connector = registry.detect(input_file)

    if not connector:
        console.print(f"[red]No connector for: {input_file}[/red]")
        raise typer.Exit(1)

    console.print(f"Connector: [cyan]{connector.connector_name}[/cyan]")
    console.print(f"Source Type: [cyan]{connector.source_type.value}[/cyan]")

    raw = connector.load(input_file)
    errors = connector.validate(raw)
    if errors:
        for e in errors:
            console.print(f"  [yellow]Validation: {e}[/yellow]")

    result = connector.extract(raw, source_path=input_file)

    table = Table(title=f"Extracted Candidates ({len(result.candidates)})")
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    table.add_column("Confidence", style="green")

    for candidate in result.candidates:
        for name, field in candidate.fields.items():
            val = str(field.value)
            if len(val) > 60:
                val = val[:57] + "..."
            table.add_row(name, val, f"{field.confidence:.2f}")

    console.print(table)


@app.command("visualize")
def visualize_pipeline(
    inputs: Annotated[Path, typer.Option("--inputs", "-i")],
    config: Annotated[Path, typer.Option("--config", "-c")],
) -> None:
    """Visualize the pipeline execution as ASCII art."""
    input_paths = _discover_inputs(inputs)
    projection_config = _load_config(config)

    console.print(Panel("[bold]Pipeline Architecture[/bold]", border_style="blue"))

    stages = [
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

    for i, stage in enumerate(stages):
        prefix = "  │" if i > 0 else "  "
        arrow = "  ▼" if i < len(stages) - 1 else "  ◆"
        style = "bold green" if i in (6, 8, 9) else "white"
        console.print(f"{prefix}\n{arrow} [{style}]{stage}[/{style}]")

    console.print()
    console.print(Panel("[bold]Execution Timeline[/bold]", border_style="green"))

    pipeline = TransformationPipeline(projection_config)
    start = time.perf_counter()
    results = pipeline.run(input_paths)
    total = (time.perf_counter() - start) * 1000

    summary = pipeline.get_summary()

    timeline = Table()
    timeline.add_column("Stage", style="cyan")
    timeline.add_column("Status", style="green")
    timeline.add_column("Details")

    timeline.add_row("Extraction", "✓", f"{len(summary.sources_processed)} sources")
    timeline.add_row("Identity Resolution", "✓", f"{summary.processed} candidate(s)")
    timeline.add_row("Merge", "✓", f"{len(summary.merge_decisions)} decisions")
    timeline.add_row("Normalization", "✓", f"{summary.normalization_count} operations")
    timeline.add_row("Projection", "✓", f"{len(results[0]) if results else 0} fields")
    timeline.add_row("Validation", "✓", f"{summary.warnings} warnings")
    timeline.add_row("Total", "✓", f"{total:.1f}ms")

    console.print(timeline)

    if summary.merge_decisions:
        console.print()
        console.print(Panel("[bold]Merge Decision Report[/bold]", border_style="yellow"))
        merge_table = Table()
        merge_table.add_column("Field", style="cyan")
        merge_table.add_column("Strategy")
        merge_table.add_column("Winner")
        merge_table.add_column("Confidence", style="green")

        for decision in summary.merge_decisions:
            winner = str(decision.winner_value)
            if len(winner) > 40:
                winner = winner[:37] + "..."
            merge_table.add_row(
                decision.field,
                decision.strategy.value,
                winner,
                f"{decision.confidence:.2f}",
            )

        console.print(merge_table)


@app.command("diff")
def diff_output(
    inputs: Annotated[Path, typer.Option("--inputs", "-i")],
    config: Annotated[Path, typer.Option("--config", "-c")],
) -> None:
    """Show JSON diff between canonical and projected output."""
    input_paths = _discover_inputs(inputs)
    projection_config = _load_config(config)
    pipeline = TransformationPipeline(projection_config)

    from candidate_transformer.identity.resolver import IdentityResolutionEngine
    from candidate_transformer.mergers.engine import MergeEngine

    extractions = pipeline._extract_all(input_paths)
    groups = IdentityResolutionEngine().resolve(extractions)

    if not groups:
        console.print("[red]No candidates extracted[/red]")
        raise typer.Exit(1)

    merge_engine = MergeEngine()
    canonical = merge_engine.merge(groups[0])

    projection_engine = __import__(
        "candidate_transformer.projection.engine",
        fromlist=["ProjectionEngine"],
    ).ProjectionEngine(projection_config)
    projected = projection_engine.project(canonical)

    canonical_keys = set(canonical.model_dump().keys())
    projected_keys = set(projected.data.keys())

    table = Table(title="Canonical → Projected Diff")
    table.add_column("Field", style="cyan")
    table.add_column("In Canonical")
    table.add_column("In Projected")
    table.add_column("Status")

    all_keys = canonical_keys | projected_keys
    for key in sorted(all_keys):
        in_c = "✓" if key in canonical_keys else "—"
        in_p = "✓" if key in projected_keys else "—"
        if key in canonical_keys and key in projected_keys:
            status = "[green]mapped[/green]"
        elif key in projected_keys:
            status = "[blue]added[/blue]"
        else:
            status = "[yellow]dropped[/yellow]"
        table.add_row(key, in_c, in_p, status)

    console.print(table)


def _print_summary(summary: object) -> None:
    """Print pipeline execution summary."""
    from candidate_transformer.models import PipelineSummary

    if not isinstance(summary, PipelineSummary):
        return

    table = Table(title="Pipeline Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Processed", str(summary.processed))
    table.add_row("Failed", str(summary.failed))
    table.add_row("Warnings", str(summary.warnings))
    table.add_row("Avg Confidence", f"{summary.average_confidence:.2f}")
    table.add_row("Duration", f"{summary.duration_ms:.1f}ms")
    table.add_row("Sources", ", ".join(summary.sources_processed))
    table.add_row("Merge Decisions", str(len(summary.merge_decisions)))

    console.print(table)


def main() -> None:
    """Entry point."""
    app()


if __name__ == "__main__":
    main()
