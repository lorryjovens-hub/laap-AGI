from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
from typing import Any
import hashlib,json,time
class DiscoveryState(str,Enum): OBSERVE="observe"; QUESTION="question"; HYPOTHESIZE="hypothesize"; PLAN="plan"; EXECUTE="execute"; VERIFY="verify"; SYNTHESIZE="synthesize"; LEARN="learn"
@dataclass(frozen=True)
class Observation:
    observation_id:str
    modality:str
    timestamp_ms:int
    content_ref:str
    confidence:float=1.0
    metadata:dict[str,Any]=field(default_factory=dict)
@dataclass(frozen=True)
class ResearchQuestion:
    question_id:str
    statement:str
    domains:tuple[str,...]
    source_observation_ids:tuple[str,...]
    priority:float=0.5
@dataclass
class ScientificCycle:
    cycle_id:str
    life_id:str
    state:DiscoveryState=DiscoveryState.OBSERVE
    observations:list[Observation]=field(default_factory=list)
    questions:list[ResearchQuestion]=field(default_factory=list)
    events:list[dict[str,Any]]=field(default_factory=list)
    def digest(self)->str:
        raw=json.dumps({"cycle_id":self.cycle_id,"life_id":self.life_id,"state":self.state.value,"observations":[o.__dict__ for o in self.observations],"questions":[q.__dict__ for q in self.questions],"events":self.events},sort_keys=True,default=str).encode()
        return hashlib.sha256(raw).hexdigest()
