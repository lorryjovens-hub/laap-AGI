"""Durable checkpoint interface and PostgreSQL implementation."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class CursorCheckpoint:
    source_id: str
    revision: str
    cursor: str
    checkpoint_hash: str
    accepted: int

class CheckpointStore(Protocol):
    def load(self, source_id: str) -> CursorCheckpoint | None: ...
    def save(self, checkpoint: CursorCheckpoint) -> None: ...

class MemoryCheckpointStore:
    def __init__(self) -> None:
        self._items: dict[str, CursorCheckpoint] = {}
    def load(self, source_id: str) -> CursorCheckpoint | None:
        return self._items.get(source_id)
    def save(self, checkpoint: CursorCheckpoint) -> None:
        self._items[checkpoint.source_id] = checkpoint

class PostgresCheckpointStore:
    def __init__(self, connection) -> None:
        self.connection = connection
    def load(self, source_id: str) -> CursorCheckpoint | None:
        with self.connection.cursor() as cur:
            cur.execute("SELECT source_id, revision, cursor, checkpoint_hash, accepted FROM math_ingestion_checkpoint WHERE source_id=%s", (source_id,))
            row = cur.fetchone()
        return CursorCheckpoint(*row) if row else None
    def save(self, checkpoint: CursorCheckpoint) -> None:
        with self.connection.cursor() as cur:
            cur.execute("""INSERT INTO math_ingestion_checkpoint(source_id,revision,cursor,checkpoint_hash,accepted)
                           VALUES (%s,%s,%s,%s,%s)
                           ON CONFLICT(source_id) DO UPDATE SET revision=EXCLUDED.revision,cursor=EXCLUDED.cursor,
                           checkpoint_hash=EXCLUDED.checkpoint_hash,accepted=EXCLUDED.accepted""",
                        (checkpoint.source_id,checkpoint.revision,checkpoint.cursor,checkpoint.checkpoint_hash,checkpoint.accepted))
        self.connection.commit()
