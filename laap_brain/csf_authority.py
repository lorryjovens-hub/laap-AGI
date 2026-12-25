"""Trusted provisioning for a single-owner CSF host; no public enrollment API."""
from __future__ import annotations
import hashlib
import secrets
import time
from contextlib import closing
from dataclasses import dataclass
from laap_brain.csf_stream import VerifiedBody, StreamError, ident, number


@dataclass(frozen=True)
class Pairing:
    brain_id: str
    epoch: str
    body_id: str
    token: str
    expires_at: int


class BodyAuthority:
    def __init__(self, journal, clock=time.time):
        self.journal = journal
        self.clock = clock
        with closing(journal._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS csf_bodies (
                body TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL,
                expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)""")

    @staticmethod
    def _digest(token):
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    def provision(self, claim, ttl=3600):
        """Operator calls only AFTER trusted LAAP ID/owner/device verification.
        Rotation invalidates the old credential; no caller-supplied token.
        """
        self.journal._check(claim)
        number(ttl, 1, 86400)
        token = secrets.token_urlsafe(32)
        expires = int(self.clock()) + ttl
        with closing(self.journal._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.journal._require_active(db)
            db.execute("""INSERT INTO csf_bodies VALUES(?,?,?,0)
                ON CONFLICT(body) DO UPDATE SET digest=excluded.digest,
                expires=excluded.expires, revoked=0""",
                (claim.body_id, self._digest(token), expires))
        return Pairing(self.journal.brain, self.journal.epoch, claim.body_id, token, expires)

    def revoke(self, claim):
        self.journal._check(claim)
        with closing(self.journal._connect()) as db, db:
            db.execute("UPDATE csf_bodies SET revoked=1 WHERE body=?", (claim.body_id,))

    def verify(self, authorization):
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return None
        token = authorization[7:]
        if not 32 <= len(token) <= 128 or not token.isascii() or not token.isalnum() and not all(c.isalnum() or c in "-_" for c in token):
            return None
        with closing(self.journal._connect()) as db:
            try:
                self.journal._require_active(db)
            except StreamError:
                return None
            row = db.execute("SELECT body FROM csf_bodies WHERE digest=? AND revoked=0 AND expires>?",
                             (self._digest(token), int(self.clock()))).fetchone()
        return VerifiedBody(self.journal.owner, self.journal.brain, row[0]) if row else None
