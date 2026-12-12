from dataclasses import dataclass
RISK_ORDER={"low":0,"medium":1,"high":2,"critical":3}
@dataclass(slots=True)
class PolicyDecision:
    allowed: bool
    reason: str
    requires_human: bool=False
class PolicyEngine:
    def __init__(self, allow=None, max_risk="low"): self.allow=allow or set(); self.max_risk=max_risk
    def evaluate(self, action):
        if action.capability not in self.allow: return PolicyDecision(False,f"capability not allowed: {action.capability}")
        if RISK_ORDER[action.risk] > RISK_ORDER[self.max_risk]: return PolicyDecision(False,f"risk exceeds policy: {action.risk}",action.risk in {"high","critical"})
        return PolicyDecision(True,"allowed")
