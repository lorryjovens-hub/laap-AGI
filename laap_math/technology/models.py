from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class TechnologyStage(StrEnum):
    DISCOVERY = "discovery"
    MECHANISM = "mechanism"
    ALGORITHM = "algorithm"
    BENCHMARK = "benchmark"
    PROTOTYPE = "prototype"
    DEPLOYMENT = "deployment"


@dataclass(frozen=True)
class Mechanism:
    mechanism_id: str
    insight_id: str
    statement: str
    engineering_levers: tuple[str, ...]
    provenance: tuple[str, ...] = ()


@dataclass(frozen=True)
class AlgorithmHypothesis:
    hypothesis_id: str
    mechanism_id: str
    target_system: str
    algorithmic_change: str
    baseline: str
    primary_metric: str
    expected_delta: float
    risk: float
    stage: TechnologyStage = TechnologyStage.ALGORITHM
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class BenchmarkSpec:
    benchmark_id: str
    hypothesis_id: str
    baseline_config: dict[str, Any]
    candidate_config: dict[str, Any]
    metric: str
    seeds: tuple[int, ...] = (0, 1, 2)
    budget: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class BenchmarkResult:
    benchmark_id: str
    baseline_score: float
    candidate_score: float
    metric: str
    seed_scores: tuple[float, ...] = ()
    evidence_refs: tuple[str, ...] = ()

    @property
    def delta(self) -> float:
        return self.candidate_score - self.baseline_score


@dataclass(frozen=True)
class CapabilityDelta:
    benchmark_id: str
    metric: str
    absolute_delta: float
    relative_delta: float
    baseline_score: float
    candidate_score: float
    confidence: float
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class TechnologyCycle:
    cycle_id: str
    insight_id: str
    mechanism_id: str
    hypothesis_id: str
    benchmark_id: str
    stage: TechnologyStage
    capability_delta: CapabilityDelta | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
