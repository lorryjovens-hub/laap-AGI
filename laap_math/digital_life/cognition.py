from __future__ import annotations
from dataclasses import dataclass, field
from .models import SensorySignal

@dataclass
class SelfModel:
    identity:str
    capabilities:set[str]=field(default_factory=set)
    limitations:set[str]=field(default_factory=set)
    permissions:set[str]=field(default_factory=set)
    beliefs:dict=field(default_factory=dict)
    current_intent:str|None=None
    uncertainty:float=.5
    def snapshot(self):
        return {"identity":self.identity,"capabilities":sorted(self.capabilities),"limitations":sorted(self.limitations),
                "permissions":sorted(self.permissions),"beliefs":self.beliefs,"current_intent":self.current_intent,
                "uncertainty":self.uncertainty}

@dataclass(frozen=True)
class Goal:
    goal_id:str
    title:str
    level:int
    parent_id:str|None=None
    priority:float=.5
    status:str="active"

class AttentionSystem:
    def __init__(self):
        self.selected=[]
    def score(self,signal:SensorySignal,goal_relevance=.5,risk=.0,uncertainty=.5):
        score=.35*signal.salience+.25*signal.confidence+.20*goal_relevance+.10*risk+.10*uncertainty
        return max(0.,min(1.,score))
    def select(self,signals,goal_relevance=.5,limit=20):
        ranked=sorted(((self.score(s,goal_relevance),s) for s in signals),key=lambda x:x[0],reverse=True)
        self.selected=[{"score":round(score,6),"signal":signal.__dict__} for score,signal in ranked[:limit]]
        return list(self.selected)

class ReflectionEngine:
    def reflect(self,events,world_snapshot,state):
        failures=[e for e in events if e.event_type in {"action_failed","verification_failed"}]
        return {"questions":[
            "What changed in the world model?",
            "Which assumption remains uncertain?",
            "What evidence is missing?",
            "What should be investigated next?"
        ],"recent_events":len(events),"failures":len(failures),
        "energy":state.energy,"integrity":state.integrity,"world":world_snapshot}
