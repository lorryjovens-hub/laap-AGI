from __future__ import annotations
from dataclasses import dataclass

@dataclass
class ResearchWorldModel:
    """Compact internal model of problems, agents, evidence, capabilities and constraints."""
    entities:dict
    relations:list
    beliefs:dict
    uncertainties:dict
    def __init__(self):
        self.entities={}; self.relations=[]; self.beliefs={}; self.uncertainties={}
    def observe(self,signal):
        for key,value in signal.content.get("entities",{}).items(): self.entities[key]=value
        self.relations.extend(signal.content.get("relations",[]))
        self.relations=self.relations[-5000:]
        self.uncertainties.update(signal.content.get("uncertainties",{}))
    def update_belief(self,key,value,confidence):
        self.beliefs[key]={"value":value,"confidence":max(0.,min(1.,confidence))}
    def query(self,key): return self.beliefs.get(key) or self.entities.get(key)
    def snapshot(self): return {"entities":len(self.entities),"relations":len(self.relations),"beliefs":len(self.beliefs),"uncertainties":len(self.uncertainties)}
