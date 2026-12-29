"""Official LAAP account as a trusted IdentityAuthority provider (opt-in).

This server adapter redeems the one-use grant from the official D1 authority.
It is not a client login, a device token issuer, or a WeChat provider.
"""
from __future__ import annotations

import hmac
import json
import re
import time
import urllib.request
from typing import Callable

from laap_brain.csf_identity import VerifiedIdentity
from laap_brain.csf_stream import StreamError

ISSUER = "https://laap.cn"
AUDIENCE = "laap-agi"
REDEEM_URL = ISSUER + "/api/v1/auth/identity-grant/redeem"
MAX_RESPONSE = 4096


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward a service bearer or grant to a redirected origin.
        return None


class LAAPGrantProvider:
    def __init__(self, service_key: str, *, clock: Callable[[], float] = time.time):
        if not isinstance(service_key, str) or not 32 <= len(service_key) <= 512:
            raise ValueError("server-only LAAP grant key required")
        if any(ord(ch) < 33 or ord(ch) > 126 for ch in service_key):
            raise ValueError("invalid LAAP grant key")
        self._key = service_key
        self._clock = clock

    def _post(self, code: str, nonce: str) -> dict:
        body = json.dumps({"code": code, "nonce": nonce, "audience": AUDIENCE}).encode("utf-8")
        req = urllib.request.Request(
            REDEEM_URL, method="POST", data=body,
            headers={"Content-Type": "application/json", "Accept": "application/json",
                     "Authorization": "Bearer " + self._key},
        )
        opener = urllib.request.build_opener(_NoRedirect())
        with opener.open(req, timeout=5) as response:
            if response.status != 200 or response.geturl() != REDEEM_URL:
                raise StreamError("identity_unverified")
            if response.headers.get_content_type() != "application/json":
                raise StreamError("identity_unverified")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise StreamError("identity_unverified")
        return json.loads(raw.decode("utf-8"))

    def __call__(self, credential: str, nonce: str) -> VerifiedIdentity:
        if not isinstance(credential, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", credential):
            raise StreamError("identity_unverified")
        if not isinstance(nonce, str) or not re.fullmatch(r"[A-Za-z0-9_-]{22,160}", nonce):
            raise StreamError("identity_unverified")
        try:
            data = self._post(credential, nonce)
            keys = {"issuer", "audience", "subject", "nonce", "authenticated_at"}
            if not isinstance(data, dict) or set(data) != keys:
                raise StreamError("identity_unverified")
            if data["issuer"] != ISSUER or data["audience"] != AUDIENCE:
                raise StreamError("identity_unverified")
            if not isinstance(data["nonce"], str) or not hmac.compare_digest(data["nonce"], nonce):
                raise StreamError("identity_unverified")
            # The ID is opaque and issued by the authoritative users table. It is
            # never inferred from an email, supplied tenant, or device identifier.
            subject = data["subject"]
            if not isinstance(subject, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", subject):
                raise StreamError("identity_unverified")
            auth_time = data["authenticated_at"]
            if type(auth_time) is not int or not 0 <= int(self._clock()) - auth_time <= 300:
                raise StreamError("identity_unverified")
            return VerifiedIdentity(ISSUER, subject, nonce, auth_time)
        except Exception:
            # Do not log or propagate credential/body/API-key contents.
            raise StreamError("identity_unverified") from None
