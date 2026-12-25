"""Durable execution coordination only; not an actuator or authorization engine.

A verified body never obtains execution permission from reading a CSF frame.
The operator/coordinator must approve a task and the executor must enforce the
fence, local permissions, cancellation and physical safety independently.
"""
from __future__ import annotations
import time
from contextlib import closing
from dataclasses import dataclass
from laap_brain.csf_stream import StreamError, ident, number


@dataclass(frozen=True)
class Lease:
    task_id: str
    body_id: str
    fence: int
    expires_at: int


class Agency:
    def __init__(self, journal, clock=time.time):
        self.journal = journal
        self.clock = clock
        with closing(journal._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS csf_agency (
                task TEXT PRIMARY KEY, body TEXT NOT NULL, fence INTEGER NOT NULL,
                expiry INTEGER NOT NULL, status TEXT NOT NULL, receipt TEXT)""")

    def grant(self, claim, task_id, ttl=30, *, approved=False):
        """Trusted coordinator only; never call directly with model/user JSON."""
        self.journal._check(claim)
        ident(task_id)
        number(ttl, 1, 300)
        if approved is not True:
            raise StreamError("approval_required")
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            old = db.execute("SELECT fence,status FROM csf_agency WHERE task=?", (task_id,)).fetchone()
            if old:
                # Expiration does not prove an action stopped. Never auto-regrant.
                raise StreamError("task_already_admitted")
            expiry = int(self.clock()) + ttl
            db.execute("INSERT INTO csf_agency VALUES(?,?,?,?,?,NULL)",
                       (task_id, claim.body_id, 1, expiry, "leased"))
            return Lease(task_id, claim.body_id, 1, expiry)

    def begin(self, claim, lease):
        """One admission only. Lost acknowledgement => uncertain, do not retry."""
        self.journal._check(claim)
        if not isinstance(lease, Lease) or claim.body_id != lease.body_id:
            raise StreamError("lease_mismatch")
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            row = db.execute("SELECT body,fence,expiry,status FROM csf_agency WHERE task=?", (lease.task_id,)).fetchone()
            if row != (lease.body_id, lease.fence, lease.expires_at, "leased") or lease.expires_at <= int(self.clock()):
                raise StreamError("lease_unavailable")
            db.execute("UPDATE csf_agency SET status='running' WHERE task=?", (lease.task_id,))

    def finish(self, claim, lease, receipt_id, outcome):
        """Receipt ID must come from the actual executor; no inference from CSF."""
        self.journal._check(claim)
        ident(receipt_id)
        if not isinstance(lease, Lease) or claim.body_id != lease.body_id or outcome not in {"completed", "failed", "cancelled", "unconfirmed"}:
            raise StreamError("invalid_receipt")
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT body,fence,expiry,status,receipt FROM csf_agency WHERE task=?", (lease.task_id,)).fetchone()
            if row == (lease.body_id, lease.fence, lease.expires_at, outcome, receipt_id):
                return
            if row != (lease.body_id, lease.fence, lease.expires_at, "running", None):
                raise StreamError("lease_unavailable")
            db.execute("UPDATE csf_agency SET status=?,receipt=? WHERE task=?", (outcome, receipt_id, lease.task_id))

    def mark_uncertain(self, task_id):
        ident(task_id)
        with closing(self.journal._connect()) as db, db:
            db.execute("UPDATE csf_agency SET status='unconfirmed' WHERE task=? AND status IN ('leased','running')", (task_id,))
