"""Reference in-memory outbox/event-bus implementation for deterministic tests."""
from __future__ import annotations

from collections import defaultdict
from typing import Callable

from .core import DomainEvent, EventEnvelope, OutboxRecord


class InMemoryOutbox:
    def __init__(self) -> None:
        self.records: dict[str, OutboxRecord] = {}

    def append(self, event: DomainEvent) -> OutboxRecord:
        if event.event_id in self.records:
            existing = self.records[event.event_id]
            if existing.event.digest != event.digest:
                raise ValueError("event_id already exists with different payload")
            return existing
        record = OutboxRecord(event)
        self.records[event.event_id] = record
        return record

    def pending(self, limit: int = 100) -> tuple[OutboxRecord, ...]:
        if limit < 1:
            raise ValueError("limit must be positive")
        return tuple(r for r in self.records.values() if r.status == "pending")[:limit]

    def mark_published(self, event_id: str) -> None:
        record = self.records.get(event_id)
        if record is None:
            raise KeyError(event_id)
        from datetime import datetime, timezone
        self.records[event_id] = OutboxRecord(record.event, "published", record.attempts, datetime.now(timezone.utc).isoformat(), record.last_error)

    def mark_failed(self, event_id: str, error: str) -> None:
        record = self.records.get(event_id)
        if record is None:
            raise KeyError(event_id)
        self.records[event_id] = OutboxRecord(record.event, "pending", record.attempts + 1, record.published_at, error)


class InMemoryEventBus:
    def __init__(self) -> None:
        self.handlers: dict[str, list[Callable[[EventEnvelope], None]]] = defaultdict(list)
        self.seen: set[tuple[str, str]] = set()

    def subscribe(self, event_type: str, handler: Callable[[EventEnvelope], None]) -> None:
        self.handlers[event_type].append(handler)

    def publish(self, envelope: EventEnvelope) -> None:
        event = envelope.event
        for handler in self.handlers.get(event.event_type.value, []):
            key = (event.event_id, getattr(handler, "__qualname__", repr(handler)))
            if key in self.seen:
                continue
            handler(envelope)
            self.seen.add(key)
