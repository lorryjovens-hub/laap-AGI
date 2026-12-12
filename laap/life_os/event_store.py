from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from typing import Iterable
from .models import Event

class EventStore:
    def append(self, event: Event) -> None: raise NotImplementedError
    def replay(self, life_id: str, after_sequence: int = 0) -> list[Event]: raise NotImplementedError

class SQLiteEventStore(EventStore):
    """Durable local event store; PostgreSQL/Redpanda can implement the same contract."""
    def __init__(self, path: str | Path = ":memory:"):
        self.path = str(path)
        self._db = sqlite3.connect(self.path)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("""CREATE TABLE IF NOT EXISTS events (
            life_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL, source TEXT NOT NULL, timestamp REAL NOT NULL,
            payload TEXT NOT NULL, provenance TEXT NOT NULL,
            UNIQUE(life_id, sequence))""")
        self._db.commit()

    def append(self, event: Event) -> None:
        self._db.execute(
            "INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (event.life_id or "", event.sequence, event.event_id, event.event_type,
             event.source, event.timestamp, json.dumps(event.payload, sort_keys=True),
             json.dumps(event.provenance, sort_keys=True)))
        self._db.commit()

    def append_many(self, events: Iterable[Event]) -> None:
        for event in events: self.append(event)

    def replay(self, life_id: str, after_sequence: int = 0) -> list[Event]:
        rows = self._db.execute(
            "SELECT event_id,event_type,source,payload,sequence,timestamp,provenance "
            "FROM events WHERE life_id=? AND sequence>? ORDER BY sequence ASC",
            (life_id, after_sequence)).fetchall()
        return [Event(row[1], row[2], json.loads(row[3]), life_id,
                      event_id=row[0], sequence=row[4], timestamp=row[5],
                      provenance=json.loads(row[6])) for row in rows]

    def close(self) -> None: self._db.close()
