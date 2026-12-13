from __future__ import annotations

from math import isfinite
from statistics import mean, pstdev

from .models import BenchmarkResult, CapabilityDelta


def capability_delta(result: BenchmarkResult) -> CapabilityDelta:
    if not all(isfinite(x) for x in (result.baseline_score, result.candidate_score)):
        raise ValueError("benchmark scores must be finite")

    absolute = result.delta
    denominator = abs(result.baseline_score)
    relative = absolute / denominator if denominator > 0 else 0.0

    confidence = 0.5
    if len(result.seed_scores) >= 2:
        spread = pstdev(result.seed_scores)
        confidence = max(0.0, min(1.0, 1.0 / (1.0 + spread)))

    return CapabilityDelta(
        benchmark_id=result.benchmark_id,
        metric=result.metric,
        absolute_delta=absolute,
        relative_delta=relative,
        baseline_score=result.baseline_score,
        candidate_score=result.candidate_score,
        confidence=confidence,
        evidence_refs=result.evidence_refs,
    )
