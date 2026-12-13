from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
from typing import Any


class VerificationGate(StrEnum):
    PROPOSED = "proposed"
    EXECUTED = "executed"
    VERIFIED = "verified"
    REJECTED = "rejected"


@dataclass(frozen=True)
class ResearchHypothesis:
    hypothesis_id: str
    problem_id: str
    statement: str
    provenance: tuple[str, ...] = ()
    confidence: float = 0.0


@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id: str
    hypothesis_id: str
    objective: str
    inputs: dict[str, Any] = field(default_factory=dict)
    budget_tokens: int = 0
    timeout_s: float = 300.0


@dataclass(frozen=True)
class ExperimentResult:
    experiment_id: str
    success: bool
    metrics: dict[str, float] = field(default_factory=dict)
    artifacts: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    error: str | None = None


@dataclass(frozen=True)
class CapabilitySnapshot:
    snapshot_id: str
    benchmark: str
    scores: dict[str, float]
    parent_snapshot_id: str | None = None


@dataclass(frozen=True)
class ImprovementProposal:
    proposal_id: str
    source_cycle_id: str
    target: str
    change: str
    expected_delta: dict[str, float]
    risk: float
    evidence_refs: tuple[str, ...] = ()
    gate: VerificationGate = VerificationGate.PROPOSED


@dataclass(frozen=True)
class ResearchCycle:
    cycle_id: str
    problem_id: str
    hypothesis_id: str
    experiment_id: str
    result_id: str
    proposal_id: str | None
    parent_trace_hash: str
    trace_hash: str
    gate: VerificationGate
    metadata: dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def compute_trace_hash(
        cycle_id: str, parent_trace_hash: str, hypothesis_id: str,
        experiment_id: str, result_id: str, proposal_id: str | None,
    ) -> str:
        payload = "|".join([
            cycle_id, parent_trace_hash, hypothesis_id, experiment_id,
            result_id, proposal_id or "",
        ]).encode()
        return sha256(payload).hexdigest()
