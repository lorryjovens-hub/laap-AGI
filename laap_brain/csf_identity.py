"""Opt-in LAAP identity authority: one personal tenant/brain, many scoped bodies.

Provider verification is a trusted host adapter, never a caller-supplied claim.
No government identifier, credential, memory content or plaintext token is stored.
SQLite reference implementation; protect the DB, HMAC key and TLS boundary.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from dataclasses import dataclass

from laap_brain.csf_stream import VerifiedBody, StreamError, ident, number

SCOPES = frozenset({"csf.read", "memory.read"})
TOKEN_TTL = 86400


@dataclass(frozen=True)
class VerifiedIdentity:
    """Only returned by a configured provider adapter after cryptographic verification.

    Adapter checks issuer, audience, nonce, signature, expiry, replay and actual
    authentication time/assurance as applicable. Do not synthesize auth_time.
    subject must be a stable, provider-issued opaque RP identifier, never a civil ID.
    A provider offering only a yes/no attestation cannot supply this identity binding.
    """
    issuer: str
    subject: str
    nonce: str
    authenticated_at: int


@dataclass(frozen=True)
class Account:
    account_id: str
    tenant_id: str
    brain_id: str


@dataclass(frozen=True)
class Device:
    account: Account
    body_id: str
    scopes: frozenset[str]
    epoch: str

    def claim(self):
        return VerifiedBody(self.account.account_id, self.account.brain_id, self.body_id)


def _token():
    return secrets.token_urlsafe(32)


def _digest(token):
    if not isinstance(token, str) or len(token) != 43 or not token.isascii() or not all(
            c.isalnum() or c in "-_" for c in token):
        raise StreamError("unauthorized")
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _id():
    return uuid.uuid4().hex


class IdentityAuthority:
    """All public methods accept bearer credentials, not caller-constructed claims."""

    def __init__(self, path, *, subject_key, providers, clock=time.time):
        if not isinstance(subject_key, bytes) or len(subject_key) < 32:
            raise ValueError("persistent subject HMAC key required")
        if not providers or any(not isinstance(k, str) or not k or not callable(v)
                                for k, v in providers.items()):
            raise ValueError("explicit provider verifier allowlist required")
        self.path = str(path)
        self._key = subject_key
        self._providers = dict(providers)
        self._clock = clock
        with closing(self._connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id TEXT PRIMARY KEY, tenant TEXT UNIQUE NOT NULL,
                    brain TEXT UNIQUE NOT NULL, enabled INTEGER NOT NULL DEFAULT 1);
                CREATE TABLE IF NOT EXISTS identities (
                    issuer TEXT NOT NULL, subject_mac TEXT NOT NULL,
                    account TEXT NOT NULL REFERENCES accounts(id),
                    PRIMARY KEY(issuer,subject_mac));
                CREATE TABLE IF NOT EXISTS sessions (
                    digest TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts(id),
                    issued INTEGER NOT NULL, expiry INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS challenges (
                    digest TEXT PRIMARY KEY, issuer TEXT NOT NULL,
                    session TEXT, expiry INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS invites (
                    digest TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts(id),
                    session TEXT NOT NULL, body TEXT UNIQUE NOT NULL,
                    scopes TEXT NOT NULL, epoch TEXT NOT NULL, expiry INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS devices (
                    body TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts(id),
                    digest TEXT UNIQUE NOT NULL, scopes TEXT NOT NULL, epoch TEXT NOT NULL,
                    expiry INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
            """)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def _tx(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _now(self):
        return int(self._clock())

    def _account(self, db, account_id):
        row = db.execute("SELECT id,tenant,brain FROM accounts WHERE id=? AND enabled=1",
                         (account_id,)).fetchone()
        if not row:
            raise StreamError("unauthorized")
        return Account(*row)

    def _session(self, db, token, *, fresh=False):
        digest = _digest(token)
        now = self._now()
        row = db.execute("SELECT account,issued FROM sessions WHERE digest=? AND expiry>?",
                         (digest, now)).fetchone()
        if not row or (fresh and now - row[1] > 300):
            raise StreamError("unauthorized")
        return self._account(db, row[0])

    def challenge(self, issuer, *, session=None, consent=False):
        """Login challenge, or explicit link challenge bound to fresh main session."""
        if issuer not in self._providers:
            raise StreamError("provider_unavailable")
        if session is not None and consent is not True:
            raise StreamError("consent_required")
        nonce = _token()
        with self._tx() as db:
            if session is not None:
                self._session(db, session, fresh=True)
            db.execute("INSERT INTO challenges VALUES(?,?,?,?)",
                       (_digest(nonce), issuer, _digest(session) if session else None,
                        self._now() + 300))
        return nonce

    def complete(self, issuer, nonce, credential, *, session=None):
        """Verify provider credential, consume challenge atomically, issue session.

        The trusted adapter performs the actual IdP protocol. Nothing from the
        credential is stored, logged or used as a path/tenant identifier.
        """
        if issuer not in self._providers:
            raise StreamError("provider_unavailable")
        nd = _digest(nonce)
        sd = _digest(session) if session is not None else None
        with closing(self._connect()) as db:
            row = db.execute("SELECT issuer,session,expiry FROM challenges WHERE digest=?",
                             (nd,)).fetchone()
        if not row or row[:2] != (issuer, sd) or row[2] <= self._now():
            raise StreamError("challenge_unavailable")
        try:
            claim = self._providers[issuer](credential, nonce)
        except Exception:
            raise StreamError("identity_unverified") from None
        if (not isinstance(claim, VerifiedIdentity) or claim.issuer != issuer
                or claim.nonce != nonce or not isinstance(claim.subject, str)
                or not 1 <= len(claim.subject) <= 512
                or type(claim.authenticated_at) is not int
                or not 0 <= self._now() - claim.authenticated_at <= 300):
            raise StreamError("identity_unverified")
        subject_mac = hmac.new(self._key, json.dumps(
            [issuer, claim.subject], ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            hashlib.sha256).hexdigest()
        token = _token()
        with self._tx() as db:
            now = self._now()
            deleted = db.execute(
                "DELETE FROM challenges WHERE digest=? AND issuer=? AND session IS ? AND expiry>?",
                (nd, issuer, sd, now)).rowcount
            if deleted != 1:
                raise StreamError("challenge_unavailable")
            linked = db.execute("SELECT account FROM identities WHERE issuer=? AND subject_mac=?",
                                (issuer, subject_mac)).fetchone()
            if session is not None:
                account = self._session(db, session, fresh=True)
                if linked and linked[0] != account.account_id:
                    raise StreamError("identity_already_bound")
                if not linked:
                    db.execute("INSERT INTO identities VALUES(?,?,?)",
                               (issuer, subject_mac, account.account_id))
                # Linking is not an account switch and does not mint a new session.
                return account, None
            if linked:
                account = self._account(db, linked[0])
            else:
                account = Account(_id(), _id(), _id())
                db.execute("INSERT INTO accounts(id,tenant,brain) VALUES(?,?,?)",
                           (account.account_id, account.tenant_id, account.brain_id))
                db.execute("INSERT INTO identities VALUES(?,?,?)",
                           (issuer, subject_mac, account.account_id))
            db.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                       (_digest(token), account.account_id, claim.authenticated_at, now + 3600))
            return account, token

    def account(self, session):
        with closing(self._connect()) as db:
            return self._session(db, session)

    def logout(self, session):
        with self._tx() as db:
            self._session(db, session)
            db.execute("DELETE FROM sessions WHERE digest=?", (_digest(session),))

    def invite(self, session, scopes, *, epoch, ttl=300):
        """Explicit owner-approved, high-entropy, one-use device enrollment secret."""
        ident(epoch)
        number(ttl, 1, 600)
        if not isinstance(scopes, list) or not scopes or any(
                not isinstance(s, str) or s not in SCOPES for s in scopes):
            raise StreamError("invalid_scope")
        code, body = _token(), _id()
        with self._tx() as db:
            account = self._session(db, session, fresh=True)
            db.execute("INSERT INTO invites VALUES(?,?,?,?,?,?,?)",
                       (_digest(code), account.account_id, _digest(session), body,
                        json.dumps(sorted(set(scopes))), epoch, self._now() + ttl))
        return body, code

    def redeem(self, code):
        """Invitation possession is the v0 enrollment proof, not device attestation."""
        token = _token()
        with self._tx() as db:
            now = self._now()
            row = db.execute("""SELECT i.account,i.body,i.scopes,i.epoch FROM invites i
                JOIN sessions s ON i.session=s.digest AND i.account=s.account
                WHERE i.digest=? AND i.expiry>? AND s.expiry>?""",
                             (_digest(code), now, now)).fetchone()
            if not row:
                raise StreamError("invite_unavailable")
            account = self._account(db, row[0])
            db.execute("DELETE FROM invites WHERE digest=?", (_digest(code),))
            db.execute("INSERT INTO devices(body,account,digest,scopes,epoch,expiry) VALUES(?,?,?,?,?,?)",
                       (row[1], account.account_id, _digest(token), row[2], row[3], now + TOKEN_TTL))
        return Device(account, row[1], frozenset(json.loads(row[2])), row[3]), token

    def verify_device(self, token, scope):
        if scope not in SCOPES:
            raise StreamError("unauthorized")
        with closing(self._connect()) as db:
            row = db.execute("""SELECT account,body,scopes,epoch FROM devices
                WHERE digest=? AND revoked=0 AND expiry>?""",
                             (_digest(token), self._now())).fetchone()
            if not row or scope not in json.loads(row[2]):
                raise StreamError("unauthorized")
            return Device(self._account(db, row[0]), row[1], frozenset(json.loads(row[2])), row[3])

    def list_devices(self, session):
        with closing(self._connect()) as db:
            account = self._session(db, session)
            rows = db.execute("""SELECT body,scopes,expiry,revoked,epoch FROM devices
                WHERE account=? ORDER BY body""", (account.account_id,)).fetchall()
            return [{"body_id": b, "scopes": json.loads(s), "expires_at": e,
                     "revoked": bool(r), "epoch": epoch} for b, s, e, r, epoch in rows]

    def revoke(self, session, body_id):
        ident(body_id)
        with self._tx() as db:
            account = self._session(db, session, fresh=True)
            if db.execute("UPDATE devices SET revoked=1 WHERE account=? AND body=?",
                          (account.account_id, body_id)).rowcount != 1:
                raise StreamError("device_unavailable")

    def disable(self, account_id):
        """Trusted operator hook only; never expose this method to device requests."""
        ident(account_id)
        with self._tx() as db:
            db.execute("UPDATE accounts SET enabled=0 WHERE id=?", (account_id,))
            db.execute("DELETE FROM sessions WHERE account=?", (account_id,))
            db.execute("DELETE FROM invites WHERE account=?", (account_id,))
            db.execute("UPDATE devices SET revoked=1 WHERE account=?", (account_id,))
