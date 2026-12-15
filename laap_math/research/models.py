from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class ExperimentStatus(str, Enum):
    PLANNED="planned"; RUNNING="running"; COMPLETED="completed"; REJECTED="rejected"

@dataclass(frozen=True)
class ExperimentPlan:
    experiment_id: str
    problem_id: str
    hypothesis_id: str
    benchmark_id: str
    metric: str
    seeds: tuple[int,...]
    budget_seconds: int=300
    budget_tokens: int=32000
    objective: str=""
    constraints: tuple[str,...]=()

@dataclass(frozen=True)
class WorkerResult:
    experiment_id: str
    worker_id: str
    status: ExperimentStatus
    metrics: dict[str,float]
    artifacts: tuple[str,...]=()
    evidence_refs: tuple[str,...]=()
    runtime_seconds: float=0.0
    error: str|None=None

@dataclass(frozen=True)
class StatisticalEvaluation:
    metric: str
    baseline_mean: float
    candidate_mean: float
    absolute_delta: float
    relative_delta: float
    sample_count: int
    variance: float
    effect_size: float
    confidence_score: float
    reproducible: bool
    significant: bool

@dataclass(frozen=True)
class ParetoPoint:
    candidate_id: str
    metrics: dict[str,float]
    dominated: bool=False

@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    experiment_id: str
    kind: str
    artifact_refs: tuple[str,...]
    checks: dict[str,bool]
    immutable_digest: str

@dataclass(frozen=True)
class ResearchRun:
    run_id: str
    problem_id: str
    plan_id: str
    status: str
    evaluation: StatisticalEvaluation|None
    evidence_id: str|None
    capability_delta: dict[str,float]
    next_hypothesis: str|None
    metadata: dict[str,Any]=field(default_factory=dict)
