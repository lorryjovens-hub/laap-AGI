"""Offline CSF host migration. Operator must fence old host/executors externally.

This does not transfer model weights or memory contents and is not distributed
consensus. Never activate two copies of a backup. Only migrate after the
authoritative memory store and all executors are quiescent.
"""
import os
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path
from laap_brain.csf_stream import CsfJournal, StreamError


def _table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()


def freeze_and_backup(journal, target, *, quiesced=False):
    """Fail closed on failed export: source remains frozen, never auto-reactivate."""
    if quiesced is not True:
        raise StreamError("quiescence_required")
    target = Path(target)
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            journal._require_active(db)
            if _table(db, "csf_agency") and db.execute(
                    "SELECT 1 FROM csf_agency WHERE status IN ('leased','running','verifying','unconfirmed') LIMIT 1").fetchone():
                raise StreamError("unresolved_execution")
            db.execute("UPDATE csf_host SET active=0 WHERE singleton=1")
            if _table(db, "csf_bodies"):
                db.execute("UPDATE csf_bodies SET revoked=1")
        with closing(journal._connect()) as source, closing(sqlite3.connect(target)) as dest:
            source.backup(dest)
        return target
    except Exception:
        target.unlink(missing_ok=True)
        raise


def activate_offline_backup(path, owner_id, brain_id, *, old_host_fenced=False):
    """Explicit operator-only cutover; rotate epoch and invalidate old tokens."""
    if old_host_fenced is not True:
        raise StreamError("external_fence_required")
    if not Path(path).is_file():
        raise StreamError("backup_missing")
    journal = CsfJournal(path, owner_id, brain_id)
    with closing(journal._connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise StreamError("backup_corrupt")
        if db.execute("SELECT active FROM csf_host WHERE singleton=1").fetchone() != (0,):
            raise StreamError("backup_not_frozen")
        if _table(db, "csf_agency") and db.execute(
                "SELECT 1 FROM csf_agency WHERE status IN ('leased','running','verifying','unconfirmed') LIMIT 1").fetchone():
            raise StreamError("unresolved_execution")
        if _table(db, "csf_bodies"):
            db.execute("UPDATE csf_bodies SET revoked=1")
        db.execute("UPDATE identity SET epoch=? WHERE singleton=1", (uuid.uuid4().hex,))
        db.execute("UPDATE csf_host SET active=1 WHERE singleton=1")
    return CsfJournal(path, owner_id, brain_id)
