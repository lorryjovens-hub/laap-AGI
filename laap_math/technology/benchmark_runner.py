from __future__ import annotations
from dataclasses import dataclass
from statistics import mean
from typing import Callable
from .models import BenchmarkSpec, BenchmarkResult

@dataclass(frozen=True)
class BenchmarkRun:
    benchmark_id: str
    baseline_scores: tuple[float, ...]
    candidate_scores: tuple[float, ...]
    metric: str
    evidence_refs: tuple[str, ...]

    @property
    def baseline_mean(self) -> float:
        return mean(self.baseline_scores)
    @property
    def candidate_mean(self) -> float:
        return mean(self.candidate_scores)

class BenchmarkRunner:
    """Reproducible baseline/candidate execution contract."""
    def run(self, spec: BenchmarkSpec, baseline: Callable[[int], float],
            candidate: Callable[[int], float], evidence_ref: str) -> BenchmarkRun:
        if not evidence_ref:
            raise ValueError("benchmark evidence reference is required")
        baseline_scores = tuple(float(baseline(seed)) for seed in spec.seeds)
        candidate_scores = tuple(float(candidate(seed)) for seed in spec.seeds)
        return BenchmarkRun(spec.benchmark_id, baseline_scores, candidate_scores, spec.metric, (evidence_ref,))

    def to_result(self, run: BenchmarkRun) -> BenchmarkResult:
        return BenchmarkResult(
            benchmark_id=run.benchmark_id,
            baseline_score=run.baseline_mean,
            candidate_score=run.candidate_mean,
            metric=run.metric,
            seed_scores=tuple(c - b for b, c in zip(run.baseline_scores, run.candidate_scores)),
            evidence_refs=run.evidence_refs,
        )
