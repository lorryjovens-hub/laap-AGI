"""Bridge canonical domain events into the existing hash-chained ResearchTrace.

The bridge is intentionally one-way: the trace records what happened, while the
domain event remains the integration primitive. This avoids two competing sources
of truth for event ordering.
"""
from __future__ import annotations

from typing import Any

from ..research_trace import ResearchTrace
from .core import DomainEvent


class ResearchTraceBridge:
    def __init__(self, trace: ResearchTrace) -> None:
        self.trace = trace

    def record(self, event: DomainEvent) -> Any:
        payload = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "aggregate_id": event.aggregate_id,
            "sequence": event.sequence,
            "payload": event.payload,
            "correlation_id": event.correlation_id,
            "causation_id": event.causation_id,
            "event_digest": event.digest,
        }
        return self.trace.emit(event.aggregate_id, event.event_type.value, payload)
