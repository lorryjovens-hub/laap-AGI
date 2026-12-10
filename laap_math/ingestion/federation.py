from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
import json
from datetime import datetime, timezone

@dataclass(frozen=True)
class SourceManifest:
    source_id: str
    uri: str
    source_kind: str
    license: str | None
    revision: str
    parser_version: str = "1"

@dataclass(frozen=True)
class CursorState:
    source_id: str
    cursor: str
    updated_at: str
    record_hash: str | None = None

@dataclass(frozen=True)
class IngestionCheckpoint:
    source_id: str
    revision: str
    cursor: str
    accepted: int
    checkpoint_hash: str

@dataclass
class SourceFederation:
    manifests: dict[str, SourceManifest] = field(default_factory=dict)
    cursors: dict[str, CursorState] = field(default_factory=dict)
    def register(self, manifest: SourceManifest) -> None:
        if not manifest.revision.strip():
            raise ValueError("source revision must be immutable and non-empty")
        self.manifests[manifest.source_id] = manifest
    def set_cursor(self, source_id: str, cursor: str, record_hash: str | None = None) -> CursorState:
        if source_id not in self.manifests: raise KeyError(source_id)
        state = CursorState(source_id, cursor, datetime.now(timezone.utc).isoformat(), record_hash)
        self.cursors[source_id] = state
        return state
    def checkpoint(self, source_id: str, cursor: str, accepted: int) -> IngestionCheckpoint:
        manifest = self.manifests[source_id]
        payload = {"source_id": source_id, "revision": manifest.revision, "cursor": cursor, "accepted": accepted}
        digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        self.set_cursor(source_id, cursor, digest)
        return IngestionCheckpoint(source_id, manifest.revision, cursor, accepted, digest)
