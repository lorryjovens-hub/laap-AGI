from __future__ import annotations

from .algorithm_synthesizer import AlgorithmSynthesizer
from .capability import capability_delta
from .mechanism_miner import MechanismMiner
from .models import (
    AlgorithmHypothesis, BenchmarkResult, BenchmarkSpec, Mechanism,
    TechnologyCycle, TechnologyStage,
)


class TechnologyLab:
    """Evidence-first bridge: verified mathematics -> measurable capability."""

    def __init__(self) -> None:
        self.miner = MechanismMiner()
        self.synthesizer = AlgorithmSynthesizer()
        self.mechanisms: dict[str, Mechanism] = {}
        self.hypotheses: dict[str, AlgorithmHypothesis] = {}
        self.benchmarks: dict[str, BenchmarkSpec] = {}
        self.results: dict[str, BenchmarkResult] = {}
        self.cycles: dict[str, TechnologyCycle] = {}

    def mechanism_from_insight(self, insight):
        mechanism = self.miner.extract(insight)
        self.mechanisms[mechanism.mechanism_id] = mechanism
        return mechanism

    def propose_algorithm(
        self, mechanism_id: str, target_system: str, baseline: str,
        metric: str, expected_delta: float, risk: float,
    ):
        mechanism = self.mechanisms[mechanism_id]
        hypothesis = self.synthesizer.synthesize(
            mechanism, target_system, baseline, metric, expected_delta, risk
        )
        self.hypotheses[hypothesis.hypothesis_id] = hypothesis
        return hypothesis

    def define_benchmark(
        self, hypothesis_id: str, baseline_config: dict, candidate_config: dict,
        metric: str, seeds=(0, 1, 2), budget=None,
    ):
        hypothesis = self.hypotheses[hypothesis_id]
        if metric != hypothesis.primary_metric:
            raise ValueError("benchmark metric must match hypothesis primary metric")
        spec = BenchmarkSpec(
            benchmark_id=f"benchmark:{hypothesis_id}",
            hypothesis_id=hypothesis_id,
            baseline_config=baseline_config,
            candidate_config=candidate_config,
            metric=metric,
            seeds=tuple(seeds),
            budget=budget or {},
        )
        self.benchmarks[spec.benchmark_id] = spec
        return spec

    def record_result(self, result: BenchmarkResult) -> TechnologyCycle:
        spec = self.benchmarks[result.benchmark_id]
        if result.metric != spec.metric:
            raise ValueError("benchmark result metric mismatch")
        if not result.evidence_refs:
            raise ValueError("benchmark result requires evidence references")

        hypothesis = self.hypotheses[spec.hypothesis_id]
        delta = capability_delta(result)
        cycle = TechnologyCycle(
            cycle_id=f"tech:{len(self.cycles) + 1}",
            insight_id=self.mechanisms[hypothesis.mechanism_id].insight_id,
            mechanism_id=hypothesis.mechanism_id,
            hypothesis_id=hypothesis.hypothesis_id,
            benchmark_id=spec.benchmark_id,
            stage=TechnologyStage.BENCHMARK,
            capability_delta=delta,
            metadata={"status": "measured", "risk": hypothesis.risk},
        )
        self.results[result.benchmark_id] = result
        self.cycles[cycle.cycle_id] = cycle
        return cycle
