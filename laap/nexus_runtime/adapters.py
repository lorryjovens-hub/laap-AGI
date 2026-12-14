from __future__ import annotations

import hashlib
from typing import Any

from laap.multimodal_runtime.perception import FusedObservation
from laap.realtime_cognition.models import ObservationEvent
from laap.scientific_runtime.models import ScientificCycle

from .models import CognitiveTrajectoryRecord, TrajectoryStage
from .trajectory import SQLiteTrajectoryStore


class MultimodalObservationAdapter:
    """Maps fused multimodal semantics into the shared V6.7 event contract.

    Frame payloads are deliberately not copied. Only timestamps, source
    metadata, normalized entities/relations and opaque artifact references cross
    into the cognitive event plane.
    """

    def to_event(
        self,
        observation: FusedObservation,
        *,
        source_id: str,
        sequence: int,
    ) -> ObservationEvent:
        if not source_id:
            raise ValueError("source_id is required")
        if sequence < 0:
            raise ValueError("sequence must be non-negative")
        if not observation.frames:
            raise ValueError("fused observation must contain at least one frame")
        if not 0.0 <= observation.uncertainty <= 1.0:
            raise ValueError("observation uncertainty must be in [0, 1]")

        entities: dict[str, dict[str, Any]] = {}
        for item in observation.entities:
            entity_id = item.get("entity_id", item.get("id"))
            if entity_id is None or not str(entity_id):
                continue
            attributes = {
                key: value for key, value in item.items()
                if key not in {"entity_id", "id"}
            }
            entities[str(entity_id)] = attributes

        relations = tuple(dict(item) for item in observation.relations)
        events = tuple(
            dict(item)
            for frame in observation.frames
            if isinstance(frame.content, dict)
            for item in frame.content.get("events", [])
            if isinstance(item, dict)
        )
        artifact_refs = tuple(dict.fromkeys(
            str(frame.metadata["artifact_ref"])
            for frame in observation.frames
            if isinstance(frame.metadata, dict)
            and frame.metadata.get("artifact_ref")
        ))
        return ObservationEvent(
            event_id=observation.observation_id,
            source_id=source_id,
            modality="multimodal",
            observed_at=max(frame.timestamp for frame in observation.frames),
            sequence=sequence,
            entities=entities,
            relations=relations,
            events=events,
            confidence=max(0.0, min(1.0, 1.0 - observation.uncertainty)),
            artifact_refs=artifact_refs,
        )


class ResearchTrajectoryAdapter:
    """Projects a MUG/scientific cycle into the shared trajectory ledger."""

    def __init__(self, store: SQLiteTrajectoryStore):
        self.store = store

    def record_cycle(
        self,
        cycle: ScientificCycle,
        *,
        trajectory_id: str,
        world_version: int = 0,
    ) -> CognitiveTrajectoryRecord:
        if not trajectory_id:
            raise ValueError("trajectory_id is required")
        occurred_at = max(
            (item.timestamp_ms / 1000.0 for item in cycle.observations),
            default=0.0,
        )
        question_summaries = []
        for question in cycle.questions:
            digest = hashlib.sha256(question.statement.encode("utf-8")).hexdigest()
            question_summaries.append({
                "question_id": question.question_id,
                "domains": question.domains,
                "priority": question.priority,
                "statement_digest": digest,
            })
        event_types = [str(item.get("type", "unknown")) for item in cycle.events]
        evidence_ids = [
            str(item["evidence_id"])
            for item in cycle.events
            if item.get("evidence_id")
        ]
        return self.store.append(
            trajectory_id=trajectory_id,
            stage=TrajectoryStage.RESEARCH,
            occurred_at=occurred_at,
            correlation_id=cycle.cycle_id,
            world_version=world_version,
            payload={
                "cycle_id": cycle.cycle_id,
                "life_id": cycle.life_id,
                "state": cycle.state.value,
                "observation_ids": [item.observation_id for item in cycle.observations],
                "question_summaries": question_summaries,
                "event_types": event_types,
                "evidence_ids": evidence_ids,
                "cycle_digest": cycle.digest(),
            },
            provenance={
                "adapter": "ResearchTrajectoryAdapter",
                "source": "laap.scientific_runtime.ScientificCycle",
                "evidence_event_count": len(evidence_ids),
            },
        )
