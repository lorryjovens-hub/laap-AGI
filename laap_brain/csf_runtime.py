"""Bind existing cognitive state and memory references to the CSF authority.

The host supplies the real memory catalog and coordinator. No new memory
contents database, implicit authority, or automatic execution is created.
"""
from __future__ import annotations
from dataclasses import dataclass
import threading
from contextlib import closing
from laap_brain.csf_stream import StreamError, ident, number, refs, publish_snapshot


@dataclass(frozen=True)
class MemoryView:
    revision: int
    references: tuple[str, ...]

    def __post_init__(self):
        number(self.revision)
        refs(list(self.references))


class CognitivePublisher:
    """Call after a committed cognitive turn, not on untrusted body events.

    memory_view must obtain a coherent committed revision plus authorized refs
    from the existing memory authority. It must fail if it cannot verify them.
    """
    def __init__(self, journal, brain_claim, bus, memory_view):
        journal._check(brain_claim)
        self.journal = journal
        self.claim = brain_claim
        self.bus = bus
        self.memory_view = memory_view
        self.lock = threading.Lock()

    def publish(self, *, event_id, expected_seq, phase, task_refs):
        with self.lock:
            view = self.memory_view()
            if not isinstance(view, MemoryView):
                raise StreamError("memory_unverified")
            snapshot = self.bus.snapshot()
            return publish_snapshot(self.journal, self.claim, snapshot,
                event_id=event_id, expected_seq=expected_seq, phase=phase,
                memory_revision=view.revision, memory_refs=list(view.references),
                task_refs=task_refs)


class MemoryRevision:
    """Durable metadata only: maps authority commit IDs to monotonically
    increasing revisions. Caller must supply real committed memory receipts.
    Does not write memory contents or claim atomicity with a separate store.
    """
    def __init__(self, journal):
        self.journal = journal
        with closing(journal._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS csf_memory_versions (
                revision INTEGER PRIMARY KEY, commit_id TEXT UNIQUE NOT NULL,
                refs TEXT NOT NULL)""")

    def record(self, commit_id, expected_revision, references):
        import json
        ident(commit_id)
        number(expected_revision)
        encoded = json.dumps(refs(references), separators=(",", ":"))
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            row = db.execute("SELECT revision,refs FROM csf_memory_versions WHERE commit_id=?", (commit_id,)).fetchone()
            if row:
                if row != (expected_revision + 1, encoded):
                    raise StreamError("memory_commit_conflict")
                return MemoryView(row[0], tuple(json.loads(row[1])))
            head = db.execute("SELECT COALESCE(MAX(revision),0) FROM csf_memory_versions").fetchone()[0]
            if head != expected_revision:
                raise StreamError("stale_memory_revision")
            revision = number(head + 1)
            db.execute("INSERT INTO csf_memory_versions VALUES(?,?,?)", (revision, commit_id, encoded))
            return MemoryView(revision, tuple(json.loads(encoded)))

    def current(self):
        import json
        with closing(self.journal._connect()) as db:
            row = db.execute("SELECT revision,refs FROM csf_memory_versions ORDER BY revision DESC LIMIT 1").fetchone()
        if row is None:
            raise StreamError("memory_unverified")
        return MemoryView(row[0], tuple(json.loads(row[1])))

    def resolve(self, claim, revision, reference, authorized_lookup):
        """Trusted caller supplies an existing owner/body-scoped memory reader.
        Only a reference committed at the requested revision can be resolved.
        Returned contents are not persisted or broadcast by CSF.
        """
        import json
        self.journal._check(claim)
        number(revision, 1)
        ident(reference)
        with closing(self.journal._connect()) as db:
            self.journal._require_active(db)
            row = db.execute("SELECT refs FROM csf_memory_versions WHERE revision=?", (revision,)).fetchone()
        if not row or reference not in json.loads(row[0]):
            raise StreamError("memory_unavailable")
        result = authorized_lookup(claim, revision, reference)
        if result is None:
            raise StreamError("memory_unavailable")
        return result
