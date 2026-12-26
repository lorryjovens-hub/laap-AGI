from laap_math.application_translation import MathematicalInsight
from laap_math.technology import (
    BenchmarkResult, TechnologyLab, TechnologyStage,
)


def _lab():
    lab = TechnologyLab()
    insight = MathematicalInsight(
        "insight:test", "proof search", "theorem", True,
        "Proof search over a machine-checkable state space.", ("AI",),
    )
    mechanism = lab.mechanism_from_insight(insight)
    hypothesis = lab.propose_algorithm(
        mechanism.mechanism_id, "proof-router", "beam-search",
        "verified proof rate", 0.2, 0.2,
    )
    lab.define_benchmark(
        hypothesis.hypothesis_id, {"router": "baseline"},
        {"router": "math-guided"}, "verified proof rate",
    )
    return lab


def test_translation_to_capability_delta():
    lab = _lab()
    result = BenchmarkResult(
        "benchmark:algo:mechanism:insight:test:proof-router",
        0.40, 0.50, "verified proof rate", (0.49, 0.50, 0.51),
        ("evidence:benchmark-1",),
    )
    cycle = lab.record_result(result)
    assert cycle.stage == TechnologyStage.BENCHMARK
    assert cycle.capability_delta is not None
    assert abs(cycle.capability_delta.absolute_delta - 0.10) < 1e-12
    assert cycle.capability_delta.relative_delta == 0.25


def test_benchmark_requires_evidence():
    lab = _lab()
    result = BenchmarkResult(
        "benchmark:algo:mechanism:insight:test:proof-router",
        0.40, 0.50, "verified proof rate",
    )
    try:
        lab.record_result(result)
    except ValueError as exc:
        assert "evidence" in str(exc)
    else:
        raise AssertionError("missing evidence must be rejected")
