"""Durable, reference-only consciousness stream, owned by one trusted brain.

No command dispatch, memory duplication, or network authentication is performed
here. The host must verify account/device identity before calling read().
"""
from __future__ import annotations
import json
import math
import re
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass

SCHEMA = "laap.csf.stream/1"
MAX_SEQ = (1 << 53) - 1
_ID = re.compile(r"[A-Za-z0-9_-]{1,96}\Z")
_PHASE = {"idle", "perceiving", "thinking", "executing", "waiting", "completed", "failed", "unconfirmed"}


class StreamError(ValueError):
    pass


def ident(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise StreamError("invalid_identifier")
    return value


def number(value, low=0, high=MAX_SEQ):
    if type(value) is not int or not low <= value <= high:
        raise StreamError("invalid_number")
    return value


@dataclass(frozen=True)
class VerifiedBody:
    """Trusted host-created claim, never deserialize from an unverified request."""
    owner_id: str
    brain_id: str
    body_id: str

    def __post_init__(self):
        for value in (self.owner_id, self.brain_id, self.body_id):
            ident(value)


def refs(values):
    if not isinstance(values, list) or len(values) > 16:
        raise StreamError("invalid_references")
    return [ident(x) for x in values]


def projection(state):
    # Only bounded state dimensions. No narrative, screen contents or commands.
    if not isinstance(state, dict) or set(state) - {"self_presence", "curiosity"}:
        raise StreamError("invalid_state")
    out = {}
    for key, value in state.items():
        if type(value) not in (int, float) or not 0 <= value <= 1 or not math.isfinite(value):
            raise StreamError("invalid_state")
        out[key] = round(value, 4)
    return out


class CsfJournal:
    """One owner/brain per database; epoch changes on a new database."""

    def __init__(self, path, owner_id, brain_id):
        self.path = str(path)
        self.owner = ident(owner_id)
        self.brain = ident(brain_id)
        with closing(self._connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS identity (singleton INTEGER PRIMARY KEY CHECK(singleton=1), owner TEXT NOT NULL, brain TEXT NOT NULL, epoch TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS frames (seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO identity VALUES (1,?,?,?)", (self.owner, self.brain, uuid.uuid4().hex))
            db.execute("CREATE TABLE IF NOT EXISTS csf_host (singleton INTEGER PRIMARY KEY CHECK(singleton=1), active INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO csf_host VALUES (1,1)")
            owner, brain, self.epoch = db.execute("SELECT owner,brain,epoch FROM identity WHERE singleton=1").fetchone()
            if (owner, brain) != (self.owner, self.brain):
                raise StreamError("authority_mismatch")

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _require_active(self, db):
        row = db.execute("SELECT h.active,i.epoch FROM csf_host h JOIN identity i ON h.singleton=i.singleton WHERE h.singleton=1").fetchone()
        if row != (1, self.epoch):
            raise StreamError("host_frozen")

    def _check(self, claim):
        if not isinstance(claim, VerifiedBody) or (claim.owner_id, claim.brain_id) != (self.owner, self.brain):
            raise StreamError("unavailable")

    def publish(self, claim, *, event_id, expected_seq, phase, memory_revision,
                state, memory_refs, task_refs):
        """Called by trusted brain coordinator only. CAS plus exact retry dedupe."""
        self._check(claim)
        ident(event_id)
        number(expected_seq)
        number(memory_revision)
        if not isinstance(phase, str) or phase not in _PHASE:
            raise StreamError("invalid_phase")
        payload = {"source_body_id": claim.body_id, "phase": phase,
                   "memory_revision": memory_revision, "state": projection(state),
                   "memory_refs": refs(memory_refs), "task_refs": refs(task_refs)}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._require_active(db)
            # Completion in the shared stream is a certification, not a model claim.
            # Keep the v1 wire shape; verify durable evidence in the same transaction.
            if phase == "completed":
                if not payload["task_refs"] or not db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='csf_execution_evidence'").fetchone():
                    raise StreamError("verified_evidence_required")
                for task_id in payload["task_refs"]:
                    row = db.execute("""SELECT a.status,e.verified FROM csf_agency a
                        JOIN csf_execution_evidence e ON a.task=e.task
                        WHERE a.task=?""", (task_id,)).fetchone()
                    if row != ("completed", 1):
                        raise StreamError("verified_evidence_required")
            existing = db.execute("SELECT seq,payload FROM frames WHERE event_id=?", (event_id,)).fetchone()
            if existing:
                if existing[1] != encoded or existing[0] != expected_seq + 1:
                    raise StreamError("event_conflict")
                return self._frame(existing[0], event_id, encoded)
            head = db.execute("SELECT COALESCE(MAX(seq),0) FROM frames").fetchone()[0]
            if head != expected_seq or head >= MAX_SEQ:
                raise StreamError("stale_cursor")
            if head:
                previous = json.loads(db.execute("SELECT payload FROM frames WHERE seq=?", (head,)).fetchone()[0])
                if memory_revision < previous["memory_revision"]:
                    raise StreamError("stale_memory_revision")
            seq = head + 1
            db.execute("INSERT INTO frames VALUES (?,?,?)", (seq, event_id, encoded))
            return self._frame(seq, event_id, encoded)

    def _frame(self, seq, event_id, payload):
        return {"schema": SCHEMA, "brain_id": self.brain, "epoch": self.epoch,
                "seq": seq, "parent_seq": seq - 1, "event_id": event_id,
                "shouldDispatchAction": False, **json.loads(payload)}

    def read(self, claim, *, epoch, after_seq=0, limit=32):
        """Consistent page, no execution. Epoch mismatch requires explicit rebind."""
        self._check(claim)
        number(after_seq)
        number(limit, 1, 64)
        if epoch != self.epoch:
            raise StreamError("epoch_mismatch")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            self._require_active(db)
            head = db.execute("SELECT COALESCE(MAX(seq),0) FROM frames").fetchone()[0]
            if after_seq > head:
                raise StreamError("stale_cursor")
            rows = db.execute("SELECT seq,event_id,payload FROM frames WHERE seq>? ORDER BY seq LIMIT ?", (after_seq, limit)).fetchall()
        frames = [self._frame(*row) for row in rows]
        cursor = frames[-1]["seq"] if frames else after_seq
        return {"schema": SCHEMA, "brain_id": self.brain, "epoch": self.epoch,
                "head": head, "cursor": cursor, "has_more": cursor < head,
                "shouldDispatchAction": False, "frames": frames}


def publish_snapshot(journal, claim, snapshot, *, event_id, expected_seq,
                     phase, memory_revision, memory_refs, task_refs):
    """Adapter for existing CognitiveStateSnapshot; no new cognitive bus."""
    return journal.publish(claim, event_id=event_id, expected_seq=expected_seq,
                           phase=phase, memory_revision=memory_revision,
                           state={"self_presence": snapshot.self_presence,
                                  "curiosity": snapshot.curiosity},
                           memory_refs=memory_refs, task_refs=task_refs)
