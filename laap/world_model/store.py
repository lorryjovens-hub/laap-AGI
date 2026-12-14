from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock

from laap.realtime_cognition.models import ObservationEvent


class SQLiteObservationStore:
    """Append-only, idempotent observation log for deterministic world replay."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        self._lock = RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS observation_events (
                event_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                sequence INTEGER NOT NULL,
                observed_at REAL NOT NULL,
                payload_json TEXT NOT NULL,
                UNIQUE(source_id, sequence)
            )
        """)
        self._db.execute("CREATE INDEX IF NOT EXISTS idx_observation_time ON observation_events(observed_at)")
        self._db.commit()

    def append(self, event: ObservationEvent) -> bool:
        event.validate()
        payload = {
            "event_id": event.event_id, "source_id": event.source_id,
            "modality": event.modality, "observed_at": event.observed_at,
            "sequence": event.sequence, "entities": event.entities,
            "relations": event.relations, "events": event.events,
            "confidence": event.confidence, "artifact_refs": event.artifact_refs,
        }
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with self._lock:
            try:
                self._db.execute(
                    "INSERT INTO observation_events(event_id,source_id,sequence,observed_at,payload_json) VALUES(?,?,?,?,?)",
                    (event.event_id, event.source_id, event.sequence, event.observed_at, encoded),
                )
                self._db.commit()
                return True
            except sqlite3.IntegrityError:
                self._db.rollback()
                return False

    def load_events(self, *, after_observed_at: float | None = None) -> tuple[ObservationEvent, ...]:
        query = "SELECT payload_json FROM observation_events"
        params: tuple = ()
        if after_observed_at is not None:
            query += " WHERE observed_at >= ?"
            params = (after_observed_at,)
        query += " ORDER BY observed_at ASC, source_id ASC, sequence ASC"
        with self._lock:
            rows = self._db.execute(query, params).fetchall()
        events = []
        for (raw,) in rows:
            item = json.loads(raw)
            events.append(ObservationEvent(
                event_id=item["event_id"], source_id=item["source_id"],
                modality=item["modality"], observed_at=item["observed_at"],
                sequence=item["sequence"], entities=item.get("entities", {}),
                relations=tuple(item.get("relations", ())),
                events=tuple(item.get("events", ())),
                confidence=item.get("confidence", 1.0),
                artifact_refs=tuple(item.get("artifact_refs", ())),
            ))
        return tuple(events)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
