"""Production ingestion run orchestration."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json, uuid
from typing import Any, Callable
from .base import SourceConnector
from .normalize import normalize_record

@dataclass(frozen=True)
class IngestionRun:
    run_id: str
    source_id: str
    revision: str
    cursor_before: str | None
    cursor_after: str | None
    fetched: int
    accepted: int
    duplicates: int
    errors: int
    status: str
    started_at: str
    finished_at: str

class ProductionIngestionRunner:
    def __init__(self, sink: Callable[[dict[str, Any]], None] | None = None,
                 artifact_store=None, dead_letter: Callable[[dict[str, Any]], None] | None = None,
                 graph_sink: Callable[[Any], None] | None = None) -> None:
        self.sink, self.artifact_store, self.dead_letter, self.graph_sink = sink, artifact_store, dead_letter, graph_sink

    def run(self, connector: SourceConnector, revision: str, cursor: str | None = None, limit: int = 100) -> IngestionRun:
        run_id = str(uuid.uuid4())
        started = datetime.now(timezone.utc).isoformat()
        fetched = accepted = duplicates = errors = 0
        seen: set[str] = set()
        next_cursor = cursor
        try:
            for record in connector.fetch(cursor=cursor, limit=limit):
                fetched += 1
                try:
                    normalized = normalize_record(record)
                    if normalized.canonical_id in seen:
                        duplicates += 1
                        continue
                    seen.add(normalized.canonical_id)
                    if self.sink:
                        record_hash = sha256(json.dumps(dict(record.payload), sort_keys=True).encode()).hexdigest()
                        self.sink({"record_hash": record_hash, "canonical_id": normalized.canonical_id,
                                   "source_id": normalized.source_id, "external_id": normalized.external_id,
                                   "record_type": normalized.record_type, "payload": dict(normalized.payload),
                                   "provenance_hash": normalized.provenance_hash})
                    if self.graph_sink:
                        self.graph_sink(normalized)
                    accepted += 1
                except Exception as exc:
                    errors += 1
                    if self.dead_letter:
                        self.dead_letter({"run_id": run_id, "external_id": record.external_id,
                                          "error_type": type(exc).__name__, "error_message": str(exc),
                                          "payload": dict(record.payload)})
            if cursor is not None and cursor.isdigit():
                next_cursor = str(int(cursor) + fetched)
            elif fetched:
                next_cursor = str(fetched)
            status = "SUCCEEDED" if errors == 0 else "SUCCEEDED_WITH_ERRORS"
        except Exception as exc:
            errors += 1
            status = "FAILED"
            if self.dead_letter:
                self.dead_letter({"run_id": run_id, "error_type": type(exc).__name__, "error_message": str(exc)})
        finished = datetime.now(timezone.utc).isoformat()
        return IngestionRun(run_id, connector.source_id, revision, cursor, next_cursor,
                            fetched, accepted, duplicates, errors, status, started, finished)
