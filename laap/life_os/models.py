from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any
import time, uuid

class LifeState(str, Enum):
    BOOTSTRAP="BOOTSTRAP"; ACTIVE="ACTIVE"; WAITING="WAITING"; DEGRADED="DEGRADED"; PAUSED="PAUSED"; RECOVERING="RECOVERING"; TERMINATED="TERMINATED"

@dataclass(slots=True)
class BodyManifest:
    body_id: str
    name: str
    body_class: str
    capabilities: list[str] = field(default_factory=list)
    sensors: list[str] = field(default_factory=list)
    actuators: list[str] = field(default_factory=list)
    compute: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    protocol_version: str = "lnp/v0"

@dataclass(slots=True)
class LifeProcess:
    life_id: str
    identity_ref: str
    state: LifeState = LifeState.BOOTSTRAP
    memory_namespace: str = ""
    goal_set: list[str] = field(default_factory=list)
    body_bindings: list[str] = field(default_factory=list)
    resource_budget: dict[str, float] = field(default_factory=dict)
    policy_set: list[str] = field(default_factory=lambda: ["default-deny"])
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    def transition(self, state: LifeState) -> None:
        allowed={LifeState.BOOTSTRAP:{LifeState.ACTIVE,LifeState.TERMINATED},LifeState.ACTIVE:{LifeState.WAITING,LifeState.DEGRADED,LifeState.PAUSED,LifeState.TERMINATED},LifeState.WAITING:{LifeState.ACTIVE,LifeState.DEGRADED,LifeState.TERMINATED},LifeState.DEGRADED:{LifeState.ACTIVE,LifeState.RECOVERING,LifeState.TERMINATED},LifeState.RECOVERING:{LifeState.ACTIVE,LifeState.DEGRADED,LifeState.TERMINATED},LifeState.PAUSED:{LifeState.ACTIVE,LifeState.TERMINATED},LifeState.TERMINATED:set()}
        if state not in allowed[self.state]: raise ValueError(f"invalid life transition: {self.state} -> {state}")
        self.state=state; self.updated_at=time.time()

@dataclass(slots=True)
class Event:
    event_type: str
    source: str
    payload: dict[str, Any]
    life_id: str | None = None
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sequence: int = 0
    timestamp: float = field(default_factory=time.time)
    schema_version: str = "laap.event/v0"
    provenance: dict[str, Any] = field(default_factory=dict)
    def to_dict(self): return asdict(self)

@dataclass(slots=True)
class ActionRequest:
    life_id: str
    body_id: str
    capability: str
    arguments: dict[str, Any] = field(default_factory=dict)
    risk: str = "low"
    budget: dict[str, float] = field(default_factory=dict)
    goal_id: str | None = None
    nonce: str = field(default_factory=lambda: str(uuid.uuid4()))
    expires_at: float = field(default_factory=lambda: time.time()+30)
    expected_effect: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class WorldEntity:
    entity_id: str
    entity_type: str
    attributes: dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0

@dataclass(slots=True)
class WorldState:
    world_id: str
    version: int = 0
    entities: dict[str, WorldEntity] = field(default_factory=dict)
    relations: list[dict[str, Any]] = field(default_factory=list)
    observations: list[dict[str, Any]] = field(default_factory=list)
    beliefs: list[dict[str, Any]] = field(default_factory=list)
