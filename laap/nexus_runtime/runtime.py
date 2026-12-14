from __future__ import annotations

from uuid import uuid4
import math
from typing import Any

from laap.realtime_cognition.models import (
    DecisionContext, DecisionResult, ObservationEvent, WorldState,
)
from laap.realtime_cognition.policy import DecisionPolicy
from laap.world_model.runtime import PersistentWorldModelRuntime
from laap.world_model.types import EntityPrediction, WorldModelSnapshot

from .models import CognitiveCycleResult, CognitiveTrajectoryRecord, TrajectoryStage
from .trajectory import SQLiteTrajectoryStore


class UnifiedNexusRuntime:
    """Composes the existing LAAP perception, world, decision and evidence path.

    V6.9 reuses V6.7/V6.8 contracts and keeps the persistent world model as the
    sole authoritative world-state reducer. This adapter projects that snapshot
    into the legacy decision-policy view; it does not maintain a second mutable
    world state.
    """

    def __init__(
        self,
        *,
        world: PersistentWorldModelRuntime,
        policy: DecisionPolicy | None = None,
        trajectory_store: SQLiteTrajectoryStore | None = None,
    ):
        self.world = world
        self.policy = policy or DecisionPolicy()
        self.trajectory_store = trajectory_store

    @staticmethod
    def _decision_view(snapshot: WorldModelSnapshot) -> WorldState:
        entities = {
            entity_id: dict(entity.attributes)
            for entity_id, entity in snapshot.entities.items()
        }
        relations = tuple(
            {
                "subject": relation.subject_id,
                "predicate": relation.predicate,
                "object": relation.object_id,
                "confidence": relation.confidence,
                "observed_at": relation.observed_at,
                **dict(relation.attributes),
            }
            for relation in snapshot.relations
        )
        # V6.8 stores a zero-initialized EMA (alpha=0.3). Normalize its
        # warm-up bias so one high-confidence observation is not reduced to
        # 30% when projected into V6.7's absolute confidence threshold.
        confidence = snapshot.confidence
        if snapshot.version > 0:
            confidence = min(
                1.0, confidence / (1.0 - (0.7 ** snapshot.version))
            )
        return WorldState(
            version=snapshot.version,
            updated_at=snapshot.updated_at,
            entities=entities,
            relations=relations,
            recent_events=snapshot.recent_events,
            source_sequences=snapshot.source_sequences,
            source_timestamps={},
            confidence=confidence,
        )

    @staticmethod
    def _prediction_payload(predictions: tuple[EntityPrediction, ...]) -> list[dict[str, Any]]:
        return [
            {
                "entity_id": item.entity_id,
                "horizon_seconds": item.horizon_seconds,
                "predicted_position": item.predicted_position,
                "velocity": item.velocity,
                "confidence": item.confidence,
                "method": item.method,
                "assumptions": item.assumptions,
                "uncertainty_radius": item.uncertainty_radius,
            }
            for item in predictions
        ]

    @staticmethod
    def _decision_payload(decision: DecisionResult) -> dict[str, Any]:
        intent = decision.intent
        return {
            "decision_id": decision.decision_id,
            "state_version": decision.state_version,
            "status": decision.status,
            "reasons": decision.reasons,
            "requires_human_review": decision.requires_human_review,
            "intent": None if intent is None else {
                "action_type": intent.action_type,
                "target": intent.target,
                "parameters": dict(intent.parameters),
                "rationale": intent.rationale,
                "confidence": intent.confidence,
                "risk": intent.risk,
                "requires_confirmation": intent.requires_confirmation,
            },
        }

    def _record(
        self,
        records: list[CognitiveTrajectoryRecord],
        *,
        trajectory_id: str,
        stage: TrajectoryStage,
        now: float,
        correlation_id: str,
        snapshot: WorldModelSnapshot,
        payload: dict[str, Any],
        provenance: dict[str, Any],
    ) -> None:
        if self.trajectory_store is None:
            return
        records.append(self.trajectory_store.append(
            trajectory_id=trajectory_id,
            stage=stage,
            occurred_at=now,
            correlation_id=correlation_id,
            world_version=snapshot.version,
            payload=payload,
            provenance=provenance,
        ))

    def cycle(
        self,
        event: ObservationEvent,
        context: DecisionContext,
        *,
        now: float,
        prediction_horizon_seconds: float | None = None,
        trajectory_id: str | None = None,
    ) -> CognitiveCycleResult:
        event.validate()
        if not math.isfinite(now) or now < event.observed_at:
            raise ValueError("now must be finite and cannot precede observation event time")
        if now < self.world.model.snapshot.updated_at:
            raise ValueError("now cannot precede the current world snapshot")
        if prediction_horizon_seconds is not None:
            if (not math.isfinite(prediction_horizon_seconds)
                    or prediction_horizon_seconds <= 0
                    or prediction_horizon_seconds > self.world.predictor.max_horizon_seconds):
                raise ValueError("prediction horizon outside configured finite range")
        context.validate()
        trajectory_id = trajectory_id or f"trajectory:{uuid4().hex}"
        correlation_id = event.event_id

        observed = self.world.observe(event)
        snapshot: WorldModelSnapshot = observed["snapshot"]
        predictions: tuple[EntityPrediction, ...] = ()
        if prediction_horizon_seconds is not None:
            predictions = self.world.predict(
                now=now, horizon_seconds=prediction_horizon_seconds
            )
        if observed["applied"]:
            decision = self.policy.decide(self._decision_view(snapshot), context, now=now)
        else:
            # A duplicate/stale event must not retrigger a proposal from old state.
            decision = DecisionResult(
                decision_id=f"decision:{uuid4().hex}",
                state_version=snapshot.version,
                status="defer",
                intent=None,
                reasons=("observation_not_applied_duplicate_or_stale",),
                requires_human_review=True,
            )

        records: list[CognitiveTrajectoryRecord] = []
        common_provenance = {
            "source_id": event.source_id,
            "event_id": event.event_id,
            "observation_sequence": event.sequence,
            "observation_applied": bool(observed["applied"]),
        }
        self._record(
            records, trajectory_id=trajectory_id, stage=TrajectoryStage.OBSERVATION,
            now=event.observed_at, correlation_id=correlation_id, snapshot=snapshot,
            payload={
                "modality": event.modality,
                "confidence": event.confidence,
                "entity_ids": sorted(event.entities),
                "relations_count": len(event.relations),
                # Persist event type labels, not arbitrary adapter payloads.
                # Raw media and unreviewed free-form content stay out of the trace.
                "event_types": [
                    str(item.get("type", "unknown")) for item in event.events
                ],
                "artifact_refs": event.artifact_refs,
            },
            provenance=common_provenance,
        )
        self._record(
            records, trajectory_id=trajectory_id, stage=TrajectoryStage.WORLD_STATE,
            now=now, correlation_id=correlation_id, snapshot=snapshot,
            payload={
                "version": snapshot.version,
                "entity_count": len(snapshot.entities),
                "relation_count": len(snapshot.relations),
                "recent_event_count": len(snapshot.recent_events),
                "confidence": snapshot.confidence,
            },
            provenance={"reducer": "TemporalWorldModel", "durable": True},
        )
        if prediction_horizon_seconds is not None:
            self._record(
                records, trajectory_id=trajectory_id, stage=TrajectoryStage.PREDICTION,
                now=now, correlation_id=correlation_id, snapshot=snapshot,
                payload={
                    "horizon_seconds": prediction_horizon_seconds,
                    "predictions": self._prediction_payload(predictions),
                },
                provenance={"model": "ConstantVelocityPredictor", "informational_only": True},
            )
        self._record(
            records, trajectory_id=trajectory_id, stage=TrajectoryStage.DECISION,
            now=now, correlation_id=correlation_id, snapshot=snapshot,
            payload=self._decision_payload(decision),
            provenance={
                "policy": type(self.policy).__name__,
                "execution_performed": False,
                "authorization_granted": False,
            },
        )
        return CognitiveCycleResult(
            trajectory_id=trajectory_id,
            observation_applied=bool(observed["applied"]),
            world_snapshot=snapshot,
            predictions=predictions,
            decision=decision,
            trajectory_records=tuple(records),
        )
