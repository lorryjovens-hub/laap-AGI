from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, Protocol
import json

@dataclass(frozen=True)
class ResearchSignal:
    signal_id:str
    life_id:str
    source:str
    content:dict
    salience:float=.5
    confidence:float=.5

class LAAPTransport(Protocol):
    def send(self, path:str, payload:dict)->dict: ...

class LAAPScienceBridge:
    """Protocol boundary between LAAP digital-life runtime and MUG science brain."""
    version="1.0"
    def __init__(self, transport:LAAPTransport):
        self.transport=transport
    def register_life(self, life_id:str)->dict:
        return self.transport.send("/api/v1/life",{"life_id":life_id})
    def push_signal(self, signal:ResearchSignal)->dict:
        return self.transport.send(f"/api/v1/life/{signal.life_id}/signals",{
            "signal_id":signal.signal_id,"source":signal.source,"type":"research_event",
            "content":signal.content,"salience":signal.salience,"confidence":signal.confidence})
    def set_goal(self, life_id:str, goal:str)->dict:
        return self.transport.send(f"/api/v1/life/{life_id}/goal",{"goal":goal})
    def request_cycle(self, life_id:str)->dict:
        return self.transport.send(f"/api/v1/life/{life_id}/step",{})
