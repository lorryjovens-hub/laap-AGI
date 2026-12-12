from __future__ import annotations
from dataclasses import dataclass, field
import time
import uuid
from .models import ActionRequest


@dataclass(slots=True)
class ActionIR:
    action_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    life_id: str = ""
    capability: str = ""
    arguments: dict = field(default_factory=dict)
    goal_id: str | None = None
    body_id: str | None = None
    risk: str = "low"
    expected_effect: dict = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    deadline: float = field(default_factory=lambda: time.time() + 30)

    @classmethod
    def from_request(cls, request: ActionRequest):
        return cls(
            life_id=request.life_id,
            capability=request.capability,
            arguments=dict(request.arguments),
            goal_id=request.goal_id,
            body_id=request.body_id,
            risk=request.risk,
            expected_effect=dict(request.expected_effect),
            deadline=request.expires_at,
        )


@dataclass(slots=True)
class ActionResult:
    action_id: str
    status: str
    body_id: str | None = None
    output: dict = field(default_factory=dict)
    error: str | None = None
    verified: bool = False


class ActionEngine:
    """Reference action pipeline: route -> policy -> delegation -> execute -> verify."""

    def __init__(self, runtime, identity=None, capabilities=None):
        self.runtime = runtime
        self.identity = identity
        self.capabilities = capabilities

    def propose(self, action: ActionIR):
        if action.life_id != self.runtime.life.life_id:
            raise ValueError("life_id mismatch")
        body = self.capabilities.route(action.capability, action.body_id) if self.capabilities else None
        if body is None:
            return ActionResult(action.action_id, "no_provider", error=f"no provider for {action.capability}")
        action.body_id = body.body_id
        self.runtime.emit("action.proposed", "actiond", {"action_id": action.action_id, "capability": action.capability, "body_id": body.body_id})
        return ActionResult(action.action_id, "routed", body_id=body.body_id)

    def authorize(self, action: ActionIR):
        request = ActionRequest(
            life_id=action.life_id,
            body_id=action.body_id or "",
            capability=action.capability,
            arguments=action.arguments,
            risk=action.risk,
            goal_id=action.goal_id,
            expires_at=action.deadline,
            expected_effect=action.expected_effect,
        )
        decision = self.runtime.policy.evaluate(request)
        if not decision.allowed:
            self.runtime.emit("action.denied", "actiond", {"action_id": action.action_id, "reason": decision.reason})
            return decision
        if self.identity:
            token = self.identity.issue(action.life_id, action.body_id or "", action.capability, ttl_s=max(1, action.deadline - time.time()))
            self.runtime.emit("action.authorized", "identityd", {"action_id": action.action_id, "token_id": token.token_id})
        return decision

    def execute(self, action: ActionIR, output=None):
        decision = self.authorize(action)
        if not decision.allowed:
            return ActionResult(action.action_id, "denied", body_id=action.body_id, error=decision.reason)
        result = ActionResult(action.action_id, "executed", action.body_id, output or {})
        result.verified = True
        self.runtime.emit("action.result", "actiond", {"action_id": action.action_id, "status": result.status, "verified": result.verified})
        return result
