from __future__ import annotations

from laap.realtime_cognition.models import ObservationEvent

from .models import EventEnvelope


def observation_event_to_envelope(
    event: ObservationEvent,
    *,
    correlation_id: str,
    emitted_at: float,
    trace_id: str | None = None,
    subject_id: str | None = None,
) -> EventEnvelope:
    """Project V6.7 observations into the canonical V6.10 event envelope.

    The adapter transfers semantic observations and opaque artifact references;
    raw media bytes and provider-specific frame objects are never copied.
    """
    event.validate()
    envelope = EventEnvelope(
        event_id=event.event_id,
        event_type="laap.observation.accepted",
        schema_version="1.0.0",
        occurred_at=float(event.observed_at),
        emitted_at=float(emitted_at),
        producer="laap.realtime_cognition",
        correlation_id=correlation_id,
        trace_id=trace_id,
        subject_id=subject_id,
        idempotency_key=f"{event.source_id}:{event.sequence}",
        payload={
            "source_id": event.source_id,
            "modality": event.modality,
            "sequence": event.sequence,
            "entities": dict(event.entities),
            "relations": list(event.relations),
            "events": list(event.events),
            "confidence": event.confidence,
            "artifact_refs": list(event.artifact_refs),
        },
        provenance={
            "source_id": event.source_id,
            "source_sequence": event.sequence,
            "adapter": "V6.7-ObservationEvent/V6.10-EventEnvelope",
        },
    )
    envelope.validate()
    return envelope
