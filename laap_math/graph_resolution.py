"""Deterministic mathematical identity resolution with ambiguity safety."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Mapping

@dataclass(frozen=True)
class IdentityCandidate:
    canonical_id: str
    score: float
    method: str
    reason: str

@dataclass(frozen=True)
class IdentityResolution:
    canonical_id: str | None
    candidates: tuple[IdentityCandidate, ...]
    ambiguous: bool

def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

def fingerprint(record_type: str, payload: Mapping[str, object]) -> str:
    stable = _norm(str(payload.get("statement") or payload.get("title") or payload.get("name") or ""))
    return sha256(f"{record_type}|{stable}".encode()).hexdigest()

class EntityResolver:
    """Exact identifiers first; never silently merges ambiguous records."""
    def resolve(self, record_type: str, payload: Mapping[str, object],
                existing: Mapping[str, Mapping[str, object]]) -> IdentityResolution:
        keys = ("doi", "oeis_id", "lmfdb_label", "arxiv_id", "declaration_id", "git_object")
        exact = []
        for cid, item in existing.items():
            for key in keys:
                if payload.get(key) and item.get(key) == payload.get(key):
                    exact.append(IdentityCandidate(cid, 1.0, "exact_identifier", key))
        unique = {c.canonical_id: c for c in exact}
        if len(unique) == 1:
            return IdentityResolution(next(iter(unique)), tuple(unique.values()), False)
        if len(unique) > 1:
            return IdentityResolution(None, tuple(unique.values()), True)
        fp = fingerprint(record_type, payload)
        candidates = []
        for cid, item in existing.items():
            if fingerprint(record_type, item) == fp:
                candidates.append(IdentityCandidate(cid, 0.92, "fingerprint", "normalized_statement"))
        candidates.sort(key=lambda x: (-x.score, x.canonical_id))
        if len(candidates) == 1:
            return IdentityResolution(candidates[0].canonical_id, tuple(candidates), False)
        return IdentityResolution(None, tuple(candidates), len(candidates) > 1)
