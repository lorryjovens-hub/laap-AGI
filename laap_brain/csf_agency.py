"""Durable execution coordination only; not an actuator or authorization engine.

A verified body never obtains execution permission from reading a CSF frame.
The operator/coordinator must approve a task and the executor must enforce the
fence, local permissions, cancellation and physical safety independently.
"""
from __future__ import annotations
import time
import re
from contextlib import closing
from dataclasses import dataclass
from laap_brain.csf_stream import StreamError, ident, number


@dataclass(frozen=True)
class Lease:
    task_id: str
    body_id: str
    fence: int
    expires_at: int


@dataclass(frozen=True)
class ExecutionEvidence:
    """Reference to an independently observable executor receipt, not model text."""
    owner_id: str
    brain_id: str
    epoch: str
    task_id: str
    body_id: str
    fence: int
    receipt_id: str
    artifact_sha256: str

    def __post_init__(self):
        for value in (self.owner_id, self.brain_id, self.epoch, self.task_id,
                      self.body_id, self.receipt_id):
            ident(value)
        number(self.fence, 1)
        if not isinstance(self.artifact_sha256, str) or not re.fullmatch(
                r"[0-9a-f]{64}", self.artifact_sha256):
            raise StreamError("invalid_artifact_digest")


class Agency:
    def __init__(self, journal, clock=time.time, *, evidence_verifier=None):
        self.journal = journal
        self.clock = clock
        self.evidence_verifier = evidence_verifier
        with closing(journal._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS csf_agency (
                task TEXT PRIMARY KEY, body TEXT NOT NULL, fence INTEGER NOT NULL,
                expiry INTEGER NOT NULL, status TEXT NOT NULL, receipt TEXT)""")

            db.execute("""CREATE TABLE IF NOT EXISTS csf_execution_evidence (
                task TEXT PRIMARY KEY, receipt TEXT UNIQUE NOT NULL,
                digest TEXT NOT NULL, epoch TEXT NOT NULL,
                verified INTEGER NOT NULL DEFAULT 0)""")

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
        if outcome == "completed":
            raise StreamError("verified_evidence_required")
        if not isinstance(lease, Lease) or claim.body_id != lease.body_id or outcome not in {"completed", "failed", "cancelled", "unconfirmed"}:
            raise StreamError("invalid_receipt")
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            row = db.execute("SELECT body,fence,expiry,status,receipt FROM csf_agency WHERE task=?", (lease.task_id,)).fetchone()
            if row == (lease.body_id, lease.fence, lease.expires_at, outcome, receipt_id):
                return
            if row != (lease.body_id, lease.fence, lease.expires_at, "running", None):
                raise StreamError("lease_unavailable")
            db.execute("UPDATE csf_agency SET status=?,receipt=? WHERE task=?", (outcome, receipt_id, lease.task_id))

    def mark_uncertain(self, task_id):
        ident(task_id)
        with closing(self.journal._connect()) as db, db:
            db.execute("UPDATE csf_agency SET status='unconfirmed' WHERE task=? AND status IN ('leased','running','verifying')", (task_id,))

    def _check_evidence(self, claim, lease, evidence):
        self.journal._check(claim)
        if not isinstance(lease, Lease) or not isinstance(evidence, ExecutionEvidence):
            raise StreamError("invalid_evidence")
        if (claim.body_id != lease.body_id or
                (evidence.owner_id, evidence.brain_id, evidence.epoch,
                 evidence.task_id, evidence.body_id, evidence.fence) !=
                (claim.owner_id, claim.brain_id, self.journal.epoch,
                 lease.task_id, lease.body_id, lease.fence)):
            raise StreamError("evidence_scope_mismatch")

    def stage_completion(self, claim, lease, evidence):
        """Durably record a receipt before verification; never run the action."""
        self._check_evidence(claim, lease, evidence)
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            row = db.execute("SELECT body,fence,expiry,status,receipt FROM csf_agency WHERE task=?",
                             (lease.task_id,)).fetchone()
            existing = db.execute("SELECT receipt,digest,epoch,verified FROM csf_execution_evidence WHERE task=?",
                                  (lease.task_id,)).fetchone()
            binding = (lease.body_id, lease.fence, lease.expires_at)
            if row and row[:3] == binding and existing:
                if (existing[:3] == (evidence.receipt_id, evidence.artifact_sha256, evidence.epoch)
                        and row[3] in ("verifying", "completed", "unconfirmed")):
                    return row[3]
                raise StreamError("evidence_conflict")
            if row != (*binding, "running", None):
                raise StreamError("lease_unavailable")
            if db.execute("SELECT 1 FROM csf_execution_evidence WHERE receipt=?",
                          (evidence.receipt_id,)).fetchone():
                raise StreamError("receipt_replay")
            db.execute("INSERT INTO csf_execution_evidence VALUES(?,?,?,?,0)",
                       (lease.task_id, evidence.receipt_id, evidence.artifact_sha256, evidence.epoch))
            db.execute("UPDATE csf_agency SET status='verifying',receipt=? WHERE task=?",
                       (evidence.receipt_id, lease.task_id))
            return "verifying"

    def verify_completion(self, claim, lease, evidence):
        """Trusted verifier resolves the receipt externally and checks postconditions.

        Verifier is host-injected, not provided by the model or request. Missing,
        false or exceptional verification is unconfirmed. A crash may leave
        verifying; recovery must not re-dispatch the action.
        """
        state = self.stage_completion(claim, lease, evidence)
        if state != "verifying":
            return state
        try:
            verified = (self.evidence_verifier is not None and
                        self.evidence_verifier(evidence) is True)
        except Exception:
            verified = False
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            row = db.execute("SELECT status FROM csf_agency WHERE task=?",
                             (lease.task_id,)).fetchone()
            if row == ("verifying",):
                status = "completed" if verified else "unconfirmed"
                db.execute("UPDATE csf_execution_evidence SET verified=? WHERE task=?",
                           (int(verified), lease.task_id))
                db.execute("UPDATE csf_agency SET status=? WHERE task=?", (status, lease.task_id))
                return status
            if row and row[0] in ("completed", "unconfirmed"):
                return row[0]
            raise StreamError("lease_unavailable")

    def task_state(self, claim, task_id):
        """Read-only projection. Historical unverified completion is unconfirmed."""
        self.journal._check(claim)
        ident(task_id)
        with closing(self.journal._connect()) as db, db:
            self.journal._require_active(db)
            row = db.execute("""SELECT a.status,e.verified,e.receipt FROM csf_agency a
                LEFT JOIN csf_execution_evidence e ON a.task=e.task
                WHERE a.task=? AND a.body=?""", (task_id, claim.body_id)).fetchone()
        if not row:
            raise StreamError("task_unavailable")
        status, verified, receipt = row
        phase = {"leased": "Planned", "running": "Executing", "verifying": "Verifying",
                 "completed": "Completed" if verified == 1 else "Unconfirmed",
                 "failed": "Failed", "cancelled": "Cancelled",
                 "unconfirmed": "Unconfirmed"}[status]
        return {"task_id": task_id, "state": phase,
                "evidence_ref": receipt if phase == "Completed" else None,
                "shouldDispatchAction": False}
