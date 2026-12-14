from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from laap.realtime_cognition.models import DecisionContext, ObservationEvent
from laap.nexus_runtime.runtime import UnifiedNexusRuntime


@dataclass(frozen=True)
class CognitiveDispatchResult:
    accepted: bool
    session_id: str
    sequence: int
    modality: str
    world_version: int | None
    observation_applied: bool
    decision: dict[str, Any] | None
    world: dict[str, Any] | None
    reason: str | None = None


class RealtimeCognitiveConsumer:
    """Converts bounded semantic duplex chunks into the canonical NEXUS cycle.

    This consumer accepts semantic projections only. It never receives raw
    camera/audio bytes and never executes ActionIntent proposals.
    """

    def __init__(
        self,
        runtime: UnifiedNexusRuntime,
        *,
        context_factory: Callable[[str, str], DecisionContext] | None = None,
        prediction_horizon_seconds: float | None = None,
    ) -> None:
        self.runtime = runtime
        self.context_factory = context_factory or (
            lambda session, modality: DecisionContext(
                goal_id=f"realtime-observation:{session}",
                goal="Maintain a current, evidence-grounded understanding of the observed session.",
                risk_tolerance=0.0,
                urgency=0.5,
                allowed_action_types=("observe", "notify", "ask_user"),
                metadata={"source": "realtime_duplex", "modality": modality},
            )
        )
        self.prediction_horizon_seconds = prediction_horizon_seconds

    @staticmethod
    def _bounded_text(value: Any, *, maximum: int = 8192) -> str:
        if not isinstance(value, str) or len(value) > maximum:
            raise ValueError("semantic text must be a bounded string")
        return value

    def consume(self, *, session_id: str, sequence: int, modality: str, encoded: bytes) -> CognitiveDispatchResult:
        if not session_id or sequence < 0:
            raise ValueError("session_id and non-negative sequence are required")
        body = json.loads(encoded.decode("utf-8"))
        payload = body.get("payload")
        metadata = body.get("metadata", {})
        if not isinstance(payload, (dict, str)) or not isinstance(metadata, dict):
            raise ValueError("invalid semantic payload")

        entities: dict[str, dict[str, Any]] = {}
        relations: tuple[dict[str, Any], ...] = ()
        events: tuple[dict[str, Any], ...] = ()
        confidence = 1.0
        observed_at = time.time()
        artifact_refs: tuple[str, ...] = ()

        if modality in {"text", "microphone"}:
            if isinstance(payload, dict):
                text = self._bounded_text(payload.get("text", payload.get("transcript")))
                confidence = float(payload.get("confidence", 1.0))
                observed_at = float(payload.get("timestamp", observed_at))
            else:
                text = self._bounded_text(payload)
            if not 0.0 <= confidence <= 1.0:
                raise ValueError("confidence must be in [0, 1]")
            events = ({"type": "user_utterance", "text": text},)
        elif modality in {"camera", "screen", "sensor"}:
            if not isinstance(payload, dict):
                raise ValueError("semantic media payload must be an object")
            raw_entities = payload.get("entities", [])
            raw_relations = payload.get("relations", [])
            raw_events = payload.get("events", [])
            if not all(isinstance(items, list) and len(items) <= 256 for items in (raw_entities, raw_relations, raw_events)):
                raise ValueError("semantic collections exceed bounds")
            for item in raw_entities:
                if not isinstance(item, dict):
                    raise ValueError("entity must be an object")
                entity_id = item.get("entity_id", item.get("id"))
                if not isinstance(entity_id, str) or not entity_id or len(entity_id) > 256:
                    raise ValueError("entity_id must be a bounded string")
                entities[entity_id] = {k: v for k, v in item.items() if k not in {"entity_id", "id"}}
            if not all(isinstance(item, dict) for item in raw_relations + raw_events):
                raise ValueError("relations and events must contain objects")
            relations = tuple(raw_relations)
            events = tuple(raw_events)
            confidence = float(payload.get("confidence", 1.0))
            observed_at = float(payload.get("timestamp", observed_at))
            ref = payload.get("artifact_ref")
            artifact_refs = (ref,) if isinstance(ref, str) and ref else ()
            if not entities and not relations and not events:
                raise ValueError("semantic projection contains no observations")
        else:
            raise ValueError(f"unsupported cognitive modality: {modality}")

        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")
        if observed_at < 0:
            raise ValueError("timestamp must be non-negative")

        event = ObservationEvent(
            event_id=f"{session_id}:{modality}:{sequence}",
            source_id=f"{session_id}:{modality}",
            modality=modality,
            observed_at=observed_at,
            sequence=sequence,
            entities=entities,
            relations=relations,
            events=events,
            confidence=confidence,
            artifact_refs=artifact_refs,
        )
        context = self.context_factory(session_id, modality)
        now = max(time.time(), observed_at)
        cycle = self.runtime.cycle(
            event,
            context,
            now=now,
            prediction_horizon_seconds=self.prediction_horizon_seconds,
            trajectory_id=f"realtime:{session_id}",
        )
        snapshot = cycle.world_snapshot
        world = {
            "version": snapshot.version,
            "updated_at": snapshot.updated_at,
            "confidence": snapshot.confidence,
            "entities": {
                key: {
                    "attributes": dict(value.attributes),
                    "first_seen_at": value.first_seen_at,
                    "last_seen_at": value.last_seen_at,
                    "observation_count": value.observation_count,
                    "velocity": value.velocity,
                    "stale": value.stale,
                }
                for key, value in snapshot.entities.items()
            },
            "relations": [
                {
                    "subject_id": item.subject_id,
                    "predicate": item.predicate,
                    "object_id": item.object_id,
                    "confidence": item.confidence,
                    "observed_at": item.observed_at,
                }
                for item in snapshot.relations
            ],
            "transitions": [
                {"entity_id": item.entity_id, "change": item.change}
                for item in snapshot.transitions
            ],
        }
        decision = self.runtime._decision_payload(cycle.decision)
        return CognitiveDispatchResult(
            accepted=True,
            session_id=session_id,
            sequence=sequence,
            modality=modality,
            world_version=snapshot.version,
            observation_applied=cycle.observation_applied,
            decision=decision,
            world=world,
        )
