"""Durable research-run event contracts and an in-memory reference store."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol

@dataclass(frozen=True)
class ResearchEvent:
    run_id: str
    sequence: int
    event_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

class ResearchEventStore(Protocol):
    def append(self, event: ResearchEvent) -> None: ...
    def list(self, run_id: str) -> list[ResearchEvent]: ...

class MemoryResearchEventStore:
    def __init__(self): self._events: dict[str, list[ResearchEvent]] = {}
    def append(self, event: ResearchEvent) -> None:
        bucket=self._events.setdefault(event.run_id, [])
        if bucket and event.sequence != bucket[-1].sequence + 1: raise ValueError("event sequence must be monotonic")
        if not bucket and event.sequence != 1: raise ValueError("first event sequence must be 1")
        bucket.append(event)
    def list(self, run_id: str) -> list[ResearchEvent]: return list(self._events.get(run_id, ()))
