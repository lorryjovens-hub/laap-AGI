"""Small domain-event service used by research/MUG/Arena adapters."""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from .core import DomainEvent, EventEnvelope, EventType
from .outbox import InMemoryEventBus, InMemoryOutbox
from .trace_bridge import ResearchTraceBridge


class EventService:
    def __init__(self, outbox=None, bus=None, trace_bridge=None) -> None:
        self.outbox = outbox or InMemoryOutbox()
        self.bus = bus or InMemoryEventBus()
        self.trace_bridge = trace_bridge

    def emit(
        self,
        event_type: EventType,
        aggregate_id: str,
        payload: dict[str, Any],
        sequence: int,
        *,
        correlation_id: str | None = None,
        causation_id: str | None = None,
        event_id: str | None = None,
    ) -> DomainEvent:
        event = DomainEvent(
            event_id or uuid4().hex,
            event_type,
            aggregate_id,
            payload,
            sequence,
            correlation_id=correlation_id,
            causation_id=causation_id,
        )
        self.outbox.append(event)
        if self.trace_bridge is not None:
            self.trace_bridge.record(event)
        return event

    def publish_pending(self, limit: int = 100) -> int:
        count = 0
        for record in self.outbox.pending(limit):
            envelope = EventEnvelope(record.event, record.event.digest)
            try:
                self.bus.publish(envelope)
            except Exception as exc:
                self.outbox.mark_failed(record.event.event_id, str(exc))
                continue
            self.outbox.mark_published(record.event.event_id)
            count += 1
        return count
