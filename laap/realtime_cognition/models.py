from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class ObservationEvent:
    """Normalized observation emitted by a sensor/perception adapter.

    Payloads are semantic facts, not raw media. Raw frames/audio remain in the
    media plane and should be referenced by opaque artifact IDs when needed.
    """
    event_id: str
    source_id: str
    modality: str
    observed_at: float
    sequence: int
    entities: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    relations: tuple[Mapping[str, Any], ...] = ()
    events: tuple[Mapping[str, Any], ...] = ()
    confidence: float = 1.0
    artifact_refs: tuple[str, ...] = ()

    def validate(self) -> None:
        if not self.event_id or not self.source_id:
            raise ValueError("event_id and source_id are required")
        if not self.modality:
            raise ValueError("modality is required")
        if self.observed_at < 0:
            raise ValueError("observed_at must be non-negative")
        if self.sequence < 0:
            raise ValueError("sequence must be non-negative")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")
        if len(self.entities) > 2048 or len(self.relations) > 4096 or len(self.events) > 4096:
            raise ValueError("observation exceeds bounded payload limits")


@dataclass(frozen=True)
class WorldState:
    version: int = 0
    updated_at: float = 0.0
    entities: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    relations: tuple[Mapping[str, Any], ...] = ()
    recent_events: tuple[Mapping[str, Any], ...] = ()
    source_sequences: Mapping[str, int] = field(default_factory=dict)
    source_timestamps: Mapping[str, float] = field(default_factory=dict)
    confidence: float = 0.0


@dataclass(frozen=True)
class DecisionContext:
    goal_id: str
    goal: str
    risk_tolerance: float = 0.2
    urgency: float = 0.5
    allowed_action_types: tuple[str, ...] = ("notify", "observe", "ask_user")
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.goal_id or not self.goal:
            raise ValueError("goal_id and goal are required")
        if not 0.0 <= self.risk_tolerance <= 1.0:
            raise ValueError("risk_tolerance must be in [0, 1]")
        if not 0.0 <= self.urgency <= 1.0:
            raise ValueError("urgency must be in [0, 1]")
        if len(self.allowed_action_types) > 64:
            raise ValueError("too many allowed action types")


@dataclass(frozen=True)
class ActionIntent:
    """A proposal only. It is not an authorization or an executed side effect."""
    action_type: str
    target: str | None
    parameters: Mapping[str, Any]
    rationale: str
    confidence: float
    risk: float
    requires_confirmation: bool = True


@dataclass(frozen=True)
class DecisionResult:
    decision_id: str
    state_version: int
    status: str
    intent: ActionIntent | None
    reasons: tuple[str, ...] = ()
    requires_human_review: bool = True
