from __future__ import annotations
from math import isfinite, sqrt
from statistics import pstdev
from .models import BenchmarkResult, CapabilityDelta

def capability_delta(result: BenchmarkResult) -> CapabilityDelta:
    values = (result.baseline_score, result.candidate_score, *result.seed_scores)
    if not all(isfinite(x) for x in values):
        raise ValueError("benchmark scores must be finite")
    absolute = result.delta
    denominator = abs(result.baseline_score)
    relative = absolute / denominator if denominator else 0.0
    confidence = max(0.0, min(1.0, 1.0 / (1.0 + pstdev(result.seed_scores)))) if len(result.seed_scores) >= 2 else 0.5
    return CapabilityDelta(
        result.benchmark_id, result.metric, absolute, relative,
        result.baseline_score, result.candidate_score, confidence, result.evidence_refs
    )
