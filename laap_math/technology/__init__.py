"""MUG V2.8 — Mathematical Technology Lab.

Turns verified mathematical insights into measurable algorithmic experiments.
"""
from .models import (
    AlgorithmHypothesis, BenchmarkResult, BenchmarkSpec, CapabilityDelta,
    Mechanism, TechnologyCycle, TechnologyStage,
)
from .engine import TechnologyLab

__all__ = [
    "AlgorithmHypothesis","BenchmarkResult","BenchmarkSpec","CapabilityDelta",
    "Mechanism","TechnologyCycle","TechnologyStage","TechnologyLab",
]
