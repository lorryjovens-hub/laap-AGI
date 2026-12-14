from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class EntityState:
    entity_id: str
    attributes: Mapping[str, Any]
    first_seen_at: float
    last_seen_at: float
    observation_count: int
    velocity: tuple[float, ...] | None = None
    stale: bool = False


@dataclass(frozen=True)
class RelationState:
    subject_id: str
    predicate: str
    object_id: str
    confidence: float
    observed_at: float
    attributes: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EntityTransition:
    entity_id: str
    change: str
    previous: Mapping[str, Any] | None
    current: Mapping[str, Any] | None


@dataclass(frozen=True)
class WorldModelSnapshot:
    version: int = 0
    updated_at: float = 0.0
    entities: Mapping[str, EntityState] = field(default_factory=dict)
    relations: tuple[RelationState, ...] = ()
    recent_events: tuple[Mapping[str, Any], ...] = ()
    transitions: tuple[EntityTransition, ...] = ()
    source_sequences: Mapping[str, int] = field(default_factory=dict)
    confidence: float = 0.0


@dataclass(frozen=True)
class EntityPrediction:
    entity_id: str
    horizon_seconds: float
    predicted_position: tuple[float, ...] | None
    velocity: tuple[float, ...] | None
    confidence: float
    method: str
    assumptions: tuple[str, ...]
    uncertainty_radius: float
