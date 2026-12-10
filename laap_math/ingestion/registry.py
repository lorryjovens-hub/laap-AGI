from __future__ import annotations
from dataclasses import dataclass
from .base import SourceConnector

@dataclass
class SourceRegistry:
    _connectors: dict[str, SourceConnector]
    def __init__(self) -> None:
        self._connectors = {}
    def register(self, connector: SourceConnector) -> None:
        if connector.source_id in self._connectors:
            raise ValueError(f"source already registered: {connector.source_id}")
        self._connectors[connector.source_id] = connector
    def get(self, source_id: str) -> SourceConnector:
        return self._connectors[source_id]
    def ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._connectors))
