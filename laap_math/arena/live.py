from __future__ import annotations
from dataclasses import dataclass
from typing import Any
@dataclass(frozen=True)
class LiveEvent:
    event_id:str
    problem_id:str
    actor_id:str
    sequence:int
    kind:str
    payload:dict[str,Any]
@dataclass
class LiveResearchFeed:
    events:dict[str,list[LiveEvent]]
    def __init__(self): self.events={}
    def publish(self,e:LiveEvent)->None:
        b=self.events.setdefault(e.problem_id,[])
        if e.sequence != len(b)+1: raise ValueError("live sequence must be monotonic")
        b.append(e)
    def tail(self,problem_id:str,limit:int=50): return tuple(self.events.get(problem_id,())[-limit:])
