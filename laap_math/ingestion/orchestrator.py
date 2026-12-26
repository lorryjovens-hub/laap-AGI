from __future__ import annotations
from dataclasses import dataclass
from .base import SourceConnector
from .federation import SourceFederation, IngestionCheckpoint
from .pipeline import IngestionPipeline

@dataclass
class FederatedIngestionOrchestrator:
    federation: SourceFederation
    pipeline: IngestionPipeline
    def run(self, connector: SourceConnector, limit: int = 100) -> IngestionCheckpoint:
        cursor_state = self.federation.cursors.get(connector.source_id)
        cursor = cursor_state.cursor if cursor_state else None
        result = self.pipeline.ingest(connector, cursor=cursor, limit=limit)
        next_cursor = str((int(cursor) if cursor else 0) + result.fetched)
        return self.federation.checkpoint(connector.source_id, next_cursor, result.accepted)
