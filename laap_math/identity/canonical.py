"""Canonical, content-addressed identities for LAAP Mathematical Research OS.

Identity is a source-of-truth primitive. It deliberately has no database or network
dependency so every service, worker and agent can derive the same identifier.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from enum import Enum
from hashlib import sha256
import json
import re
from typing import Any, Mapping

_ID_RE = re.compile(r"^laap:[a-z0-9_]+:[a-z0-9_]+:v[0-9]+:sha256:[0-9a-f]{64}$")


class IdentityError(ValueError):
    pass


def _normalize(value: Any) -> Any:
    if is_dataclass(value):
        value = asdict(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {str(k): _normalize(value[k]) for k in sorted(value, key=lambda x: str(x))}
    if isinstance(value, (list, tuple)):
        return [_normalize(v) for v in value]
    if isinstance(value, set | frozenset):
        return sorted((_normalize(v) for v in value), key=lambda x: json.dumps(x, sort_keys=True, separators=(",", ":")))
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise IdentityError("non-finite float cannot participate in canonical identity")
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(_normalize(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def make_identity(domain: str, kind: str, payload: Any, *, version: int = 1) -> "CanonicalIdentity":
    if not domain or not kind or version < 1:
        raise IdentityError("domain, kind and positive identity version are required")
    digest = sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    return CanonicalIdentity(domain, kind, version, digest)


class CanonicalIdentity:
    __slots__ = ("domain", "kind", "version", "digest")

    def __init__(self, domain: str, kind: str, version: int, digest: str):
        if not _ID_RE.fullmatch(f"laap:{domain}:{kind}:v{version}:sha256:{digest}"):
            raise IdentityError("invalid canonical identity components")
        self.domain, self.kind, self.version, self.digest = domain, kind, version, digest

    @property
    def value(self) -> str:
        return f"laap:{self.domain}:{self.kind}:v{self.version}:sha256:{self.digest}"

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"CanonicalIdentity({self.value!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CanonicalIdentity) and self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    @classmethod
    def parse(cls, value: str) -> "CanonicalIdentity":
        m = _ID_RE.fullmatch(value)
        if not m:
            raise IdentityError("invalid canonical identity")
        parts = value.split(":")
        return cls(parts[1], parts[2], int(parts[3][1:]), parts[5])


def verify_identity(identity: str | CanonicalIdentity, domain: str, kind: str, payload: Any, *, version: int = 1) -> bool:
    expected = make_identity(domain, kind, payload, version=version)
    actual = identity.value if isinstance(identity, CanonicalIdentity) else identity
    return actual == expected.value
