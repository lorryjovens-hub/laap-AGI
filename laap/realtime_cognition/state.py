from __future__ import annotations

from dataclasses import replace
from typing import Any

from .models import ObservationEvent, WorldState


class TemporalWorldState:
    """Deterministic, bounded reducer for semantic observation events."""

    def __init__(self, *, max_entities: int = 4096, max_relations: int = 8192,
                 max_recent_events: int = 256, max_clock_skew_seconds: float = 30.0):
        self.max_entities = max_entities
        self.max_relations = max_relations
        self.max_recent_events = max_recent_events
        self.max_clock_skew_seconds = max_clock_skew_seconds
        self._state = WorldState()
        self._seen_event_ids: set[str] = set()

    @property
    def snapshot(self) -> WorldState:
        return self._state

    def apply(self, event: ObservationEvent) -> tuple[WorldState, bool]:
        event.validate()
        if event.event_id in self._seen_event_ids:
            return self._state, False

        previous_seq = self._state.source_sequences.get(event.source_id, -1)
        previous_time = self._state.source_timestamps.get(event.source_id, 0.0)
        if event.sequence <= previous_seq:
            return self._state, False
        if event.observed_at + self.max_clock_skew_seconds < previous_time:
            return self._state, False

        entities = {k: dict(v) for k, v in self._state.entities.items()}
        for entity_id, attributes in event.entities.items():
            if not entity_id:
                continue
            prior = entities.get(entity_id, {})
            # Latest event wins per field; adapters should include explicit nulls
            # when a field is intentionally cleared.
            entities[entity_id] = {**prior, **dict(attributes)}
        if len(entities) > self.max_entities:
            # Deterministic bounded state: retain most recently updated entity IDs
            # from this event first, then stable lexical order for the remainder.
            current_ids = list(event.entities.keys())
            keep = set(current_ids[-self.max_entities:])
            for entity_id in sorted(entities):
                if len(keep) >= self.max_entities:
                    break
                keep.add(entity_id)
            entities = {k: entities[k] for k in sorted(keep) if k in entities}

        relations = list(self._state.relations)
        if event.relations:
            relations.extend(dict(x) for x in event.relations)
            relations = relations[-self.max_relations:]

        recent = list(self._state.recent_events)
        recent.extend(dict(x) for x in event.events)
        recent = recent[-self.max_recent_events:]

        sequences = dict(self._state.source_sequences)
        timestamps = dict(self._state.source_timestamps)
        sequences[event.source_id] = event.sequence
        timestamps[event.source_id] = max(previous_time, event.observed_at)
        confidence = min(1.0, max(0.0, (self._state.confidence * 0.7) + (event.confidence * 0.3)))
        self._state = WorldState(
            version=self._state.version + 1,
            updated_at=max(self._state.updated_at, event.observed_at),
            entities=entities,
            relations=tuple(relations),
            recent_events=tuple(recent),
            source_sequences=sequences,
            source_timestamps=timestamps,
            confidence=confidence,
        )
        self._seen_event_ids.add(event.event_id)
        # Keep dedupe memory bounded. Sequence checks remain the primary guard.
        if len(self._seen_event_ids) > 10000:
            self._seen_event_ids = set(list(self._seen_event_ids)[-5000:])
        return self._state, True
