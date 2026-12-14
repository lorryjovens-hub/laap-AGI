from __future__ import annotations

from dataclasses import replace
from threading import RLock
from typing import Any

from laap.realtime_cognition.models import ObservationEvent
from .types import EntityState, EntityTransition, RelationState, WorldModelSnapshot


class TemporalWorldModel:
    """Thread-safe temporal entity/relation model with deterministic replay."""

    def __init__(self, *, max_entities: int = 10000, max_relations: int = 20000,
                 max_recent_events: int = 512, entity_stale_after_seconds: float = 10.0):
        if min(max_entities, max_relations, max_recent_events) <= 0:
            raise ValueError("world model bounds must be positive")
        if entity_stale_after_seconds <= 0:
            raise ValueError("entity_stale_after_seconds must be positive")
        self.max_entities = max_entities
        self.max_relations = max_relations
        self.max_recent_events = max_recent_events
        self.entity_stale_after_seconds = entity_stale_after_seconds
        self._snapshot = WorldModelSnapshot()
        self._seen: set[str] = set()
        self._lock = RLock()

    @property
    def snapshot(self) -> WorldModelSnapshot:
        with self._lock:
            return self._snapshot

    def apply(self, event: ObservationEvent) -> tuple[WorldModelSnapshot, bool]:
        event.validate()
        with self._lock:
            if event.event_id in self._seen:
                return self._snapshot, False
            previous_seq = self._snapshot.source_sequences.get(event.source_id, -1)
            if event.sequence <= previous_seq:
                return self._snapshot, False

            entities = dict(self._snapshot.entities)
            transitions: list[EntityTransition] = []
            for entity_id, incoming in event.entities.items():
                if not entity_id:
                    continue
                attrs = dict(incoming)
                prior = entities.get(entity_id)
                if attrs.get("lifecycle") in {"deleted", "removed"}:
                    if prior is not None:
                        entities.pop(entity_id, None)
                        transitions.append(EntityTransition(entity_id, "removed", dict(prior.attributes), None))
                    continue
                prior_attrs = dict(prior.attributes) if prior else {}
                merged = {**prior_attrs, **attrs}
                velocity = self._estimate_velocity(prior, merged, event.observed_at)
                current = EntityState(
                    entity_id=entity_id,
                    attributes=merged,
                    first_seen_at=prior.first_seen_at if prior else event.observed_at,
                    last_seen_at=max(prior.last_seen_at, event.observed_at) if prior else event.observed_at,
                    observation_count=(prior.observation_count + 1) if prior else 1,
                    velocity=velocity if velocity is not None else (prior.velocity if prior else None),
                    stale=False,
                )
                entities[entity_id] = current
                transitions.append(EntityTransition(
                    entity_id, "updated" if prior else "created",
                    prior_attrs if prior else None, merged,
                ))

            if len(entities) > self.max_entities:
                # Keep recently observed entities first, then most recently seen.
                ordered = sorted(entities.values(), key=lambda e: (e.last_seen_at, e.entity_id), reverse=True)
                entities = {e.entity_id: e for e in ordered[:self.max_entities]}

            relation_map = {
                (r.subject_id, r.predicate, r.object_id): r
                for r in self._snapshot.relations
            }
            for raw in event.relations:
                subject = str(raw.get("subject", raw.get("subject_id", "")))
                predicate = str(raw.get("predicate", ""))
                obj = str(raw.get("object", raw.get("object_id", "")))
                if not subject or not predicate or not obj:
                    continue
                confidence = float(raw.get("confidence", event.confidence))
                if not 0.0 <= confidence <= 1.0:
                    raise ValueError("relation confidence must be in [0, 1]")
                relation_map[(subject, predicate, obj)] = RelationState(
                    subject, predicate, obj, confidence, event.observed_at,
                    {k: v for k, v in raw.items() if k not in {"subject", "subject_id", "predicate", "object", "object_id", "confidence"}},
                )
            relations = sorted(relation_map.values(), key=lambda r: (r.observed_at, r.subject_id, r.predicate, r.object_id))[-self.max_relations:]

            recent = (list(self._snapshot.recent_events) + [dict(x) for x in event.events])[-self.max_recent_events:]
            sequences = dict(self._snapshot.source_sequences)
            sequences[event.source_id] = event.sequence
            # Mark entities stale against the incoming event's event-time clock.
            entities = {
                key: replace(value, stale=(event.observed_at - value.last_seen_at) > self.entity_stale_after_seconds)
                for key, value in entities.items()
            }
            snapshot = WorldModelSnapshot(
                version=self._snapshot.version + 1,
                updated_at=max(self._snapshot.updated_at, event.observed_at),
                entities=entities,
                relations=tuple(relations),
                recent_events=tuple(recent),
                transitions=tuple(transitions),
                source_sequences=sequences,
                confidence=min(1.0, max(0.0, self._snapshot.confidence * 0.7 + event.confidence * 0.3)),
            )
            self._snapshot = snapshot
            self._seen.add(event.event_id)
            if len(self._seen) > 20000:
                self._seen = set(sorted(self._seen)[-10000:])
            return snapshot, True

    @staticmethod
    def _estimate_velocity(prior: EntityState | None, attrs: dict[str, Any],
                           observed_at: float) -> tuple[float, ...] | None:
        if prior is None:
            return None
        old = prior.attributes.get("position")
        new = attrs.get("position")
        if not isinstance(old, (list, tuple)) or not isinstance(new, (list, tuple)):
            return None
        dt = observed_at - prior.last_seen_at
        if dt <= 0 or len(old) != len(new) or not old:
            return None
        try:
            velocity = tuple((float(n) - float(o)) / dt for o, n in zip(old, new))
        except (TypeError, ValueError, ZeroDivisionError):
            return None
        return velocity if all(abs(v) < float("inf") for v in velocity) else None

    def mark_stale(self, *, now: float) -> WorldModelSnapshot:
        with self._lock:
            if now < self._snapshot.updated_at:
                raise ValueError("now cannot precede world model timestamp")
            entities = {
                key: replace(value, stale=(now - value.last_seen_at) > self.entity_stale_after_seconds)
                for key, value in self._snapshot.entities.items()
            }
            self._snapshot = replace(self._snapshot, entities=entities)
            return self._snapshot
