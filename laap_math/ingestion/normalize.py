"""Deterministic normalization and canonical identity resolution."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json, re
from typing import Any, Mapping

@dataclass(frozen=True)
class CanonicalRecord:
    canonical_id: str
    source_id: str
    external_id: str
    record_type: str
    payload: Mapping[str, Any]
    provenance_hash: str

def canonical_key(record_type: str, payload: Mapping[str, Any]) -> str:
    title = str(payload.get("title") or payload.get("name") or payload.get("statement") or "").strip().lower()
    title = re.sub(r"\s+", " ", title)
    namespace = str(payload.get("namespace") or payload.get("doi") or payload.get("id") or "")
    return sha256(f"{record_type}|{namespace}|{title}".encode("utf-8")).hexdigest()

def normalize_record(record) -> CanonicalRecord:
    payload = dict(record.payload)
    canonical_id = canonical_key(record.record_type, payload)
    provenance = {"source_id": record.source_id, "source_uri": record.source_uri,
                  "external_id": record.external_id, "parser_version": record.parser_version}
    ph = sha256(json.dumps(provenance, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return CanonicalRecord(canonical_id, record.source_id, record.external_id,
                           record.record_type, payload, ph)
