from __future__ import annotations

from .models import AlgorithmHypothesis, Mechanism


class AlgorithmSynthesizer:
    """Convert an extracted mechanism into a falsifiable algorithm hypothesis."""

    def synthesize(
        self,
        mechanism: Mechanism,
        target_system: str,
        baseline: str,
        metric: str,
        expected_delta: float,
        risk: float,
    ) -> AlgorithmHypothesis:
        if not 0.0 <= expected_delta <= 1.0:
            raise ValueError("expected_delta must be in [0,1]")
        if not 0.0 <= risk <= 1.0:
            raise ValueError("risk must be in [0,1]")

        change = "; ".join(mechanism.engineering_levers)
        return AlgorithmHypothesis(
            hypothesis_id=f"algo:{mechanism.mechanism_id}:{target_system}",
            mechanism_id=mechanism.mechanism_id,
            target_system=target_system,
            algorithmic_change=f"Apply {change} using the verified mathematical mechanism",
            baseline=baseline,
            primary_metric=metric,
            expected_delta=expected_delta,
            risk=risk,
        )
