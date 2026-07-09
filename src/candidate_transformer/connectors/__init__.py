"""Source connectors for heterogeneous data ingestion."""

from candidate_transformer.connectors.registry import ConnectorRegistry, get_default_registry

__all__ = ["ConnectorRegistry", "get_default_registry"]
