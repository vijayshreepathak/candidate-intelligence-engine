"""Provenance tracking engine for full audit trails."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from candidate_transformer.models import ProvenanceRecord


class ProvenanceEngine:
    """Track provenance for every field transformation."""

    def __init__(self) -> None:
        self._records: list[ProvenanceRecord] = []

    def record(
        self,
        field: str,
        value: Any,
        source: str,
        connector: str,
        method: str,
        *,
        confidence: float = 0.0,
        chain: list[str] | None = None,
    ) -> ProvenanceRecord:
        """Record a provenance entry."""
        record = ProvenanceRecord(
            field=field,
            value=value,
            source=source,
            connector=connector,
            method=method,
            timestamp=datetime.now(UTC),
            confidence=confidence,
            transformation_chain=chain or [],
        )
        self._records.append(record)
        return record

    def add_transformation(self, field: str, step: str) -> None:
        """Add a transformation step to the latest record for a field."""
        for record in reversed(self._records):
            if record.field == field:
                record.transformation_chain.append(step)
                break

    def get_field_provenance(self, field: str) -> list[ProvenanceRecord]:
        """Get all provenance records for a field."""
        return [r for r in self._records if r.field == field]

    def get_all_records(self) -> list[ProvenanceRecord]:
        """Get all provenance records."""
        return list(self._records)

    def clear(self) -> None:
        """Clear all provenance records."""
        self._records.clear()

    def build_audit_trail(self, field: str) -> str:
        """Build human-readable audit trail for a field."""
        records = self.get_field_provenance(field)
        if not records:
            return f"No provenance records for field: {field}"

        lines = [f"Audit Trail for '{field}':", ""]
        for i, record in enumerate(records):
            lines.append(f"  [{i + 1}] Source: {record.source}")
            lines.append(f"      Connector: {record.connector}")
            lines.append(f"      Method: {record.method}")
            lines.append(f"      Value: {record.value}")
            lines.append(f"      Confidence: {record.confidence:.2f}")
            if record.transformation_chain:
                chain = " → ".join(record.transformation_chain)
                lines.append(f"      Chain: {chain}")
            lines.append("")

        return "\n".join(lines)

    def build_provenance_tree(self, field: str) -> dict[str, Any]:
        """Build a tree structure for provenance visualization."""
        records = self.get_field_provenance(field)
        if not records:
            return {"field": field, "tree": [], "message": "No provenance data"}

        tree: list[dict[str, Any]] = []
        for record in records:
            nodes = []
            for step in record.transformation_chain:
                nodes.append({"step": step, "type": "transformation"})
            nodes.append({
                "step": f"merge winner ({record.source})",
                "type": "merge",
                "confidence": record.confidence,
            })

            tree.append({
                "source": record.source,
                "connector": record.connector,
                "method": record.method,
                "value": record.value,
                "confidence": record.confidence,
                "chain": nodes,
            })

        return {"field": field, "tree": tree}
