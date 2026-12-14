from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone

@dataclass(frozen=True)
class MemoryItem:
    memory_id:str; kind:str; content:str; confidence:float=0.0
    evidence_ids:tuple[str,...]=(); tags:tuple[str,...]=(); metadata:dict=field(default_factory=dict)
    created_at:str=field(default_factory=lambda:datetime.now(timezone.utc).isoformat())

class ResearchMemory:
    """Typed long-term research memory; failures and counterexamples are first-class."""
    KINDS={"problem","hypothesis","experiment","evidence","proof","failure","counterexample","mechanism","benchmark","capability","decision","publication"}
    def __init__(self): self.items={}
    def remember(self,item:MemoryItem):
        if item.kind not in self.KINDS: raise ValueError("unsupported research memory kind")
        self.items[item.memory_id]=item; return item
    def recall(self,kind=None,tag=None,limit=100):
        rows=list(self.items.values())
        if kind: rows=[x for x in rows if x.kind==kind]
        if tag: rows=[x for x in rows if tag in x.tags]
        return rows[-limit:]
    def contradictions(self,subject):
        return [x for x in self.items.values() if x.kind in {"failure","counterexample"} and subject in x.content]
