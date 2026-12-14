from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from laap.realtime_cognition.models import DecisionResult
from laap.world_model.types import EntityPrediction, WorldModelSnapshot


class TrajectoryStage(str, Enum):
    OBSERVATION = "observation"
    WORLD_STATE = "world_state"
    PREDICTION = "prediction"
    DECISION = "decision"
    RESEARCH = "research"
    VERIFICATION = "verification"
    REFLECTION = "reflection"
    MEMORY_COMMIT = "memory_commit"


@dataclass(frozen=True)
class CognitiveTrajectoryRecord:
    trajectory_id: str
    sequence: int
    stage: TrajectoryStage
    occurred_at: float
    correlation_id: str
    world_version: int
    payload: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    previous_digest: str | None = None
    digest: str = ""


@dataclass(frozen=True)
class CognitiveCycleResult:
    trajectory_id: str
    observation_applied: bool
    world_snapshot: WorldModelSnapshot
    predictions: tuple[EntityPrediction, ...]
    decision: DecisionResult
    trajectory_records: tuple[CognitiveTrajectoryRecord, ...] = ()
