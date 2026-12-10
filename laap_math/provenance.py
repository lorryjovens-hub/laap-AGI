"""Provenance and content-addressed identity primitives."""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

@dataclass(slots=True, frozen=True)
class ProvenanceRecord:
    source_uri: str
    source_kind: str
    source_hash: str
    license: str | None = None
    parser_version: str | None = None
    retrieved_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

def content_hash(payload: Any) -> str:
    canonical=json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",",":"))
    return hashlib.sha256(canonical.encode()).hexdigest()
