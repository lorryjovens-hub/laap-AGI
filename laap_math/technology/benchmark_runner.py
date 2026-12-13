from __future__ import annotations
from dataclasses import dataclass
from statistics import mean

from .models import BenchmarkResult, BenchmarkSpec
from .sandbox import AlgorithmSandbox, ExperimentSpec

@dataclass(frozen=True)
class BenchmarkRun:
    benchmark_id: str
    results: tuple[BenchmarkResult, ...]
    aggregate: BenchmarkResult

class BenchmarkRunner:
    def __init__(self, sandbox: AlgorithmSandbox) -> None:
        self.sandbox = sandbox

    def run(self, spec: BenchmarkSpec, baseline_algorithm: str, candidate_algorithm: str, metric: str) -> BenchmarkRun:
        if metric != spec.metric:
            raise ValueError("metric mismatch")
        baseline_scores: list[float] = []
        candidate_scores: list[float] = []
        results: list[BenchmarkResult] = []
        for seed in spec.seeds:
            b = self.sandbox.run(ExperimentSpec(f"{spec.benchmark_id}:baseline:{seed}", spec.benchmark_id, baseline_algorithm, spec.baseline_config, seed, spec.budget))
            c = self.sandbox.run(ExperimentSpec(f"{spec.benchmark_id}:candidate:{seed}", spec.benchmark_id, candidate_algorithm, spec.candidate_config, seed, spec.budget))
            if b.status != "completed" or c.status != "completed":
                raise RuntimeError(f"benchmark seed {seed} did not complete")
            bs, cs = b.metrics[metric], c.metrics[metric]
            baseline_scores.append(bs); candidate_scores.append(cs)
            results.append(BenchmarkResult(f"{spec.benchmark_id}:seed:{seed}", bs, cs, metric, (cs,), (b.experiment_id, c.experiment_id)))
        aggregate = BenchmarkResult(
            spec.benchmark_id, mean(baseline_scores), mean(candidate_scores), metric,
            tuple(candidate_scores), tuple(ref for r in results for ref in r.evidence_refs)
        )
        return BenchmarkRun(spec.benchmark_id, tuple(results), aggregate)
