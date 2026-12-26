"""Production incremental synchronization coordinator."""
from __future__ import annotations
from dataclasses import dataclass
from .base import SourceConnector
from .checkpoint_store import CheckpointStore, CursorCheckpoint
from .federation import SourceFederation
from .production import ProductionIngestionRunner
from .scheduler import SourceScheduler

@dataclass(frozen=True)
class SyncResult:
    source_id: str
    status: str
    cursor_before: str | None
    cursor_after: str | None
    fetched: int
    accepted: int
    duplicates: int
    errors: int

class GlobalSyncCoordinator:
    def __init__(self, federation: SourceFederation, checkpoints: CheckpointStore,
                 scheduler: SourceScheduler, runner: ProductionIngestionRunner) -> None:
        self.federation, self.checkpoints, self.scheduler, self.runner = federation, checkpoints, scheduler, runner

    def sync(self, connector: SourceConnector, revision: str, limit: int | None = None) -> SyncResult:
        policy = self.scheduler.acquire(connector.source_id)
        checkpoint = self.checkpoints.load(connector.source_id)
        cursor = checkpoint.cursor if checkpoint and checkpoint.revision == revision else None
        effective_limit = min(limit or policy.max_records_per_run, policy.max_records_per_run)
        run = self.runner.run(connector, revision=revision, cursor=cursor, limit=effective_limit)
        if run.status == "FAILED":
            self.scheduler.failure(connector.source_id)
        else:
            self.scheduler.success(connector.source_id)
            if run.cursor_after is not None:
                cp = self.federation.checkpoint(connector.source_id, run.cursor_after, run.accepted)
                self.checkpoints.save(CursorCheckpoint(cp.source_id, cp.revision, cp.cursor, cp.checkpoint_hash, cp.accepted))
        return SyncResult(connector.source_id, run.status, run.cursor_before, run.cursor_after,
                          run.fetched, run.accepted, run.duplicates, run.errors)
