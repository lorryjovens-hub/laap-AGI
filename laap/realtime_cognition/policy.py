from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from .models import ActionIntent, DecisionContext, DecisionResult, WorldState


@dataclass(frozen=True)
class DecisionPolicyConfig:
    min_observation_confidence: float = 0.55
    min_intent_confidence: float = 0.65
    max_automatic_risk: float = 0.10
    max_state_age_seconds: float = 2.0
    require_confirmation_for_all_actions: bool = True

    def validate(self) -> None:
        for name in ("min_observation_confidence", "min_intent_confidence", "max_automatic_risk"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
        if self.max_state_age_seconds <= 0:
            raise ValueError("max_state_age_seconds must be positive")


class DecisionPolicy:
    """Converts current state into a bounded action proposal, never execution."""

    def __init__(self, config: DecisionPolicyConfig | None = None):
        self.config = config or DecisionPolicyConfig()
        self.config.validate()

    def decide(self, state: WorldState, context: DecisionContext,
               *, now: float) -> DecisionResult:
        context.validate()
        reasons: list[str] = []
        if state.version == 0:
            reasons.append("no_observation_state")
        if state.confidence < self.config.min_observation_confidence:
            reasons.append("observation_confidence_below_threshold")
        if now < state.updated_at or now - state.updated_at > self.config.max_state_age_seconds:
            reasons.append("world_state_stale")
        if reasons:
            return DecisionResult(f"decision:{uuid4().hex}", state.version,
                                  "defer", None, tuple(reasons), True)

        # V6.7 intentionally starts with a safe, explainable baseline policy.
        # Domain policies can be registered later; no implicit physical action.
        salient = state.recent_events[-1] if state.recent_events else {}
        event_type = str(salient.get("type", ""))
        if event_type in {"hazard_detected", "collision_risk", "system_fault"}:
            risk = float(salient.get("risk", 1.0))
            confidence = float(salient.get("confidence", state.confidence))
            if not 0.0 <= risk <= 1.0 or not 0.0 <= confidence <= 1.0:
                return DecisionResult(f"decision:{uuid4().hex}", state.version,
                                      "defer", None, ("invalid_event_scores",), True)
            action_type = "notify"
            if action_type not in context.allowed_action_types:
                return DecisionResult(f"decision:{uuid4().hex}", state.version,
                                      "blocked", None, ("action_not_allowed_by_goal_policy",), True)
            if confidence < self.config.min_intent_confidence:
                return DecisionResult(f"decision:{uuid4().hex}", state.version,
                                      "defer", None, ("intent_confidence_below_threshold",), True)
            intent = ActionIntent(
                action_type=action_type,
                target=str(salient.get("target")) if salient.get("target") is not None else None,
                parameters={"event_type": event_type, "risk": risk},
                rationale=f"Detected {event_type}; notify without changing the environment.",
                confidence=confidence,
                risk=risk,
                requires_confirmation=self.config.require_confirmation_for_all_actions
                    or risk > self.config.max_automatic_risk,
            )
            return DecisionResult(f"decision:{uuid4().hex}", state.version,
                                  "proposed", intent, (), True)

        return DecisionResult(f"decision:{uuid4().hex}", state.version,
                              "no_action", None, ("no_policy_trigger",), False)
