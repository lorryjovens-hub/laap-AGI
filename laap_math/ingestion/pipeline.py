from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any, Callable, Iterable
from .base import SourceConnector, SourceRecord

@dataclass
class IngestionResult:
    source_id: str
    fetched: int = 0
    accepted: int = 0
    duplicates: int = 0
    errors: list[str] = field(default_factory=list)

class IngestionPipeline:
    def __init__(self, normalizer: Callable[[SourceRecord], Iterable[dict[str, Any]]] | None = None,
                 sink: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.normalizer = normalizer or self._identity_normalizer
        self.sink = sink
        self._seen_hashes: set[str] = set()

    @staticmethod
    def _identity_normalizer(record: SourceRecord) -> Iterable[dict[str, Any]]:
        yield dict(record.payload)

    @staticmethod
    def record_hash(record: SourceRecord) -> str:
        payload = {"source_id": record.source_id, "external_id": record.external_id,
                   "record_type": record.record_type, "payload": record.payload}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return sha256(canonical.encode("utf-8")).hexdigest()

    def ingest(self, connector: SourceConnector, cursor: str | None = None, limit: int = 100) -> IngestionResult:
        result = IngestionResult(source_id=connector.source_id)
        for record in connector.fetch(cursor=cursor, limit=limit):
            result.fetched += 1
            digest = self.record_hash(record)
            if digest in self._seen_hashes:
                result.duplicates += 1
                continue
            self._seen_hashes.add(digest)
            try:
                normalized = list(self.normalizer(record))
                if self.sink:
                    for entity in normalized:
                        self.sink(entity)
                result.accepted += len(normalized)
            except Exception as exc:
                result.errors.append(f"{record.external_id}: {exc}")
        return result
