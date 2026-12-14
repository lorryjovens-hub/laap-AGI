from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from .bus import ResearchEventBus, ResearchEnvelope

@dataclass(frozen=True)
class AuthorityDecision:
    allowed:bool
    reason:str
    requires_authorization:bool=True
    risk:float=0.0

@dataclass(frozen=True)
class CognitiveCycle:
    cycle_id:str
    life_id:str
    phase:str
    attention:list[dict]
    goal:str|None
    intent:dict|None
    authority:AuthorityDecision
    reflection:dict
    evidence_required:bool=True

class CognitiveKernel:
    """Unifies LAAP life state with MUG scientific cognition without granting external authority."""
    EXTERNAL_ACTIONS=frozenset({"send","purchase","publish","deploy","modify_production","control_device","transfer"})
    def __init__(self,bus:ResearchEventBus|None=None):
        self.bus=bus or ResearchEventBus()
    def authorize(self,intent:dict|None)->AuthorityDecision:
        if not intent:
            return AuthorityDecision(False,"no action intent",False,0.0)
        action=str(intent.get("action","")).lower()
        risk=float(intent.get("risk",0.0))
        if action in self.EXTERNAL_ACTIONS:
            return AuthorityDecision(False,"external side effect requires LAAP authorization",True,risk)
        if bool(intent.get("requires_authorization",True)):
            return AuthorityDecision(False,"authorization required by intent",True,risk)
        if risk>0.8:
            return AuthorityDecision(False,"risk exceeds autonomous research threshold",True,risk)
        return AuthorityDecision(True,"bounded research action permitted",False,risk)
    def cycle(self,life)->CognitiveCycle:
        intent=life.deliberate()
        authority=self.authorize(intent.__dict__ if intent else None)
        reflection=life.reflect()
        cycle=CognitiveCycle(
            cycle_id=f"cycle:{life.life_id}:{life.state.cycle}",
            life_id=life.life_id, phase=life.state.phase.value,
            attention=[x.__dict__ if hasattr(x,"__dict__") else dict(x) for x in life.attention.selected],
            goal=life.state.active_goal, intent=intent.__dict__ if intent else None,
            authority=authority, reflection=reflection,
        )
        self.bus.publish(self.bus.envelope(life.life_id,"cognitive.cycle","mug",{
            "cycle":cycle.__dict__,"authority":authority.__dict__
        }))
        return cycle
