from dataclasses import dataclass
from typing import Iterable
from .base import SourceRecord

@dataclass
class StaticConnector:
    """Deterministic connector used by tests and local fixtures."""
    source_id: str
    source_kind: str
    records: list[SourceRecord]
    def fetch(self, cursor: str | None = None, limit: int = 100) -> Iterable[SourceRecord]:
        start = int(cursor or 0)
        yield from self.records[start:start + limit]
