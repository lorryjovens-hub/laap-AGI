from __future__ import annotations
import hashlib
import json
import sqlite3
from .models import ResearchEvent

class EventStore:
    """Append-only research event log with hash-linked records."""
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS mug_runtime_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            stage TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            trace_id TEXT NOT NULL,
            parent_event_id TEXT,
            event_hash TEXT NOT NULL UNIQUE
        )""")
        columns = {row[1] for row in self.db.execute(
            "PRAGMA table_info(mug_runtime_events)"
        ).fetchall()}
        if "parent_hash" not in columns:
            self.db.execute(
                "ALTER TABLE mug_runtime_events ADD COLUMN parent_hash TEXT"
            )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_runtime_events_trace "
            "ON mug_runtime_events(trace_id, occurred_at)"
        )
        self.db.commit()

    def append(self, event: ResearchEvent) -> str:
        previous = self.db.execute("SELECT event_hash FROM mug_runtime_events WHERE trace_id=? ORDER BY occurred_at DESC LIMIT 1", (event.trace_id,)).fetchone()
        parent = event.parent_event_id or (previous["event_hash"] if previous else "GENESIS")
        body = {"event_id": event.event_id, "type": event.event_type, "stage": event.stage.value, "subject": event.subject_id, "payload": event.payload, "occurred_at": event.occurred_at, "trace_id": event.trace_id, "parent": parent}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        self.db.execute("INSERT INTO mug_runtime_events(event_id,event_type,stage,subject_id,payload_json,occurred_at,trace_id,parent_event_id,parent_hash,event_hash) VALUES (?,?,?,?,?,?,?,?,?,?)", (event.event_id, event.event_type, event.stage.value, event.subject_id, json.dumps(event.payload, sort_keys=True, default=str), event.occurred_at, event.trace_id, event.parent_event_id, parent if parent != "GENESIS" else None, digest))
        self.db.commit()
        return digest

    def verify_trace(self, trace_id: str) -> dict:
        rows = self.db.execute(
            "SELECT * FROM mug_runtime_events WHERE trace_id=? ORDER BY occurred_at, rowid",
            (trace_id,),
        ).fetchall()
        previous = "GENESIS"
        verified = True
        failures = []
        for row in rows:
            body = {
                "event_id": row["event_id"], "type": row["event_type"], "stage": row["stage"],
                "subject": row["subject_id"], "payload": json.loads(row["payload_json"]),
                "occurred_at": row["occurred_at"], "trace_id": row["trace_id"],
                "parent": row["parent_hash"] or "GENESIS",
            }
            digest = hashlib.sha256(
                json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()
            ).hexdigest()
            if digest != row["event_hash"] or (row["parent_hash"] or "GENESIS") != previous:
                verified = False
                failures.append(row["event_id"])
            previous = row["event_hash"]
        return {"trace_id": trace_id, "verified": verified, "events": len(rows), "failures": failures}

    def recent(self, limit: int = 50):
        """Return the newest runtime events across all research traces."""
        rows = self.db.execute(
            "SELECT * FROM mug_runtime_events ORDER BY occurred_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def trace(self, trace_id: str, limit: int = 100):
        rows = self.db.execute("SELECT * FROM mug_runtime_events WHERE trace_id=? ORDER BY occurred_at LIMIT ?", (trace_id, limit)).fetchall()
        return [dict(r) for r in rows]
