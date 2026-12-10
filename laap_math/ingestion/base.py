from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Protocol

@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    source_uri: str
    source_kind: str
    external_id: str
    record_type: str
    payload: Mapping[str, Any]
    license: str | None = None
    retrieved_at: str | None = None
    parser_version: str = "1"

class SourceConnector(Protocol):
    source_id: str
    source_kind: str
    def fetch(self, cursor: str | None = None, limit: int = 100) -> Iterable[SourceRecord]: ...
