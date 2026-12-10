"""Canonical mathematical research entities."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

class EntityType(str, Enum):
    OBJECT="object"; STRUCTURE="structure"; DEFINITION="definition"; PROPERTY="property"
    RELATION="relation"; THEOREM="theorem"; PROOF="proof"; CONJECTURE="conjecture"
    COUNTEREXAMPLE="counterexample"; PROBLEM="problem"; ALGORITHM="algorithm"
    EXPERIMENT="experiment"; PAPER="paper"

class Status(str, Enum):
    PROPOSED="proposed"; OPEN="open"; VERIFIED="verified"; DISPROVED="disproved"; PARTIAL="partial"

@dataclass(slots=True)
class MathEntity:
    id: str
    type: EntityType
    name: str
    statement: str = ""
    status: Status = Status.PROPOSED
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now)
    source_ids: list[str] = field(default_factory=list)

@dataclass(slots=True, frozen=True)
class MathEdge:
    source: str
    relation: str
    target: str
    confidence: float = 1.0
    provenance: str = "laap"

@dataclass(slots=True)
class ResearchEpisode:
    id: str
    problem_id: str
    hypothesis_ids: list[str] = field(default_factory=list)
    experiment_ids: list[str] = field(default_factory=list)
    counterexample_ids: list[str] = field(default_factory=list)
    proof_attempt_ids: list[str] = field(default_factory=list)
    result_id: str | None = None
    lessons: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)
