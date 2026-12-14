from __future__ import annotations

from .models import DecisionContext, DecisionResult, ObservationEvent
from .policy import DecisionPolicy
from .state import TemporalWorldState


class RealtimeCognitiveRuntime:
    """V6.7 perception → temporal state → decision proposal runtime.

    The runtime is synchronous and deterministic at its boundary. Transport,
    model inference, scheduling, and external action execution are adapters owned
    by other LAAP subsystems.
    """

    def __init__(self, *, state: TemporalWorldState | None = None,
                 policy: DecisionPolicy | None = None):
        self.state = state or TemporalWorldState()
        self.policy = policy or DecisionPolicy()

    def observe(self, event: ObservationEvent) -> dict:
        snapshot, applied = self.state.apply(event)
        return {"applied": applied, "state": snapshot}

    def decide(self, context: DecisionContext, *, now: float) -> DecisionResult:
        return self.policy.decide(self.state.snapshot, context, now=now)

    def cycle(self, event: ObservationEvent, context: DecisionContext,
              *, now: float) -> dict:
        observation = self.observe(event)
        decision = self.decide(context, now=now)
        return {"observation": observation, "decision": decision}
