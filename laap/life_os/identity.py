from __future__ import annotations
from dataclasses import dataclass, field
import hashlib
import hmac
import secrets
import time
import uuid


@dataclass(slots=True, frozen=True)
class IdentityRoot:
    identity_id: str
    public_id: str
    created_at: float


@dataclass(slots=True)
class DelegatedCapability:
    token_id: str
    life_id: str
    body_id: str
    capability: str
    issued_at: float
    expires_at: float
    nonce: str
    signature: str
    scopes: dict[str, str] = field(default_factory=dict)

    def active(self, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        return self.issued_at <= now < self.expires_at


class IdentityAuthority:
    """Reference identity authority.

    The signing secret represents an identity-root secret held by the authority;
    it is never copied into a body manifest. Production deployments should replace
    this HMAC reference implementation with KMS/HSM-backed asymmetric signatures.
    """

    def __init__(self, identity_id: str | None = None, secret: bytes | None = None):
        self.root = IdentityRoot(identity_id or str(uuid.uuid4()), secrets.token_hex(16), time.time())
        self._secret = secret or secrets.token_bytes(32)
        self._tokens: dict[str, DelegatedCapability] = {}

    def issue(self, life_id: str, body_id: str, capability: str, ttl_s: float = 60.0, scopes=None):
        issued = time.time()
        token_id = str(uuid.uuid4())
        nonce = secrets.token_urlsafe(18)
        expires = issued + ttl_s
        payload = f"{token_id}|{life_id}|{body_id}|{capability}|{issued:.6f}|{expires:.6f}|{nonce}"
        signature = hmac.new(self._secret, payload.encode(), hashlib.sha256).hexdigest()
        token = DelegatedCapability(token_id, life_id, body_id, capability, issued, expires, nonce, signature, scopes or {})
        self._tokens[token_id] = token
        return token

    def verify(self, token: DelegatedCapability, now: float | None = None) -> bool:
        if not token.active(now):
            return False
        payload = f"{token.token_id}|{token.life_id}|{token.body_id}|{token.capability}|{token.issued_at:.6f}|{token.expires_at:.6f}|{token.nonce}"
        expected = hmac.new(self._secret, payload.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, token.signature) and self._tokens.get(token.token_id) == token

    def revoke(self, token_id: str) -> None:
        self._tokens.pop(token_id, None)
