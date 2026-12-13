"""MUG V2.7 — RSI-ready mathematical research loop.

Bounded, evidence-first research feedback. No direct model-weight or production mutation.
"""
from .models import (
    CapabilitySnapshot, ExperimentResult, ExperimentSpec, ImprovementProposal,
    ResearchCycle, ResearchHypothesis, VerificationGate,
)
from .engine import ResearchLoop, ResearchLoopConfig

__all__ = [
    "CapabilitySnapshot","ExperimentResult","ExperimentSpec","ImprovementProposal",
    "ResearchCycle","ResearchHypothesis","ResearchLoop","ResearchLoopConfig",
    "VerificationGate",
]
