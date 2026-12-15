"""Canonical Research Kernel models.

These are deliberately small contracts. Existing V2.0/V2.1 runtime objects can be
adapted into these records without requiring a flag-day rewrite.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from ..identity import make_identity


class ActorKind(StrEnum):
    HUMAN = "human"
    AGENT = "agent"
    SYSTEM = "system"
    INSTITUTION = "institution"


@dataclass(frozen=True)
class ResearchActor:
    actor_id: str
    kind: ActorKind
    display_name: str
    model_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ResearchObjective:
    objective_id: str
    statement: str
    domain: str
    constraints: tuple[str, ...] = ()
    success_criteria: tuple[str, ...] = ()

    @classmethod
    def create(cls, statement: str, domain: str, constraints: tuple[str, ...] = (), success_criteria: tuple[str, ...] = ()) -> "ResearchObjective":
        ident = make_identity("research", "objective", {
            "statement": statement,
            "domain": domain,
            "constraints": constraints,
            "success_criteria": success_criteria,
        })
        return cls(str(ident), statement, domain, constraints, success_criteria)


@dataclass(frozen=True)
class ResearchFailure:
    failure_id: str
    run_id: str
    category: str
    message: str
    recoverable: bool = True
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResearchDecision:
    decision_id: str
    run_id: str
    action: str
    rationale: str
    evidence_ids: tuple[str, ...] = ()
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0,1]")
