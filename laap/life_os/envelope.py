from __future__ import annotations
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class SignedActionEnvelope:
    envelope_id: str
    action_id: str
    life_id: str
    body_id: str
    capability: str
    nonce: str
    issued_at: float
    expires_at: float
    arguments: dict
    signature: str

class ActionSigner:
    """Reference signer; production should use KMS/HSM-backed asymmetric keys."""
    def __init__(self, secret: bytes): self._secret = secret

    def sign(self, *, action_id, life_id, body_id, capability, nonce, arguments, ttl_s=30.0):
        issued = time.time()
        expires = issued + ttl_s
        envelope_id = str(uuid.uuid4())
        material = self._material(envelope_id, action_id, life_id, body_id, capability,
                                  nonce, issued, expires, arguments)
        signature = hmac.new(self._secret, material, hashlib.sha256).hexdigest()
        return SignedActionEnvelope(envelope_id, action_id, life_id, body_id, capability,
                                    nonce, issued, expires, dict(arguments), signature)

    def verify(self, envelope, now=None):
        now = time.time() if now is None else now
        if now >= envelope.expires_at or now < envelope.issued_at: return False
        expected = hmac.new(self._secret, self._material(
            envelope.envelope_id, envelope.action_id, envelope.life_id, envelope.body_id,
            envelope.capability, envelope.nonce, envelope.issued_at, envelope.expires_at,
            envelope.arguments), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, envelope.signature)

    @staticmethod
    def _material(*parts):
        return json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str).encode()
