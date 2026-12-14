from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from datetime import datetime, timezone

class LifePhase(StrEnum):
    WAKE="wake"; PERCEIVE="perceive"; INTERPRET="interpret"; DELIBERATE="deliberate"
    ACT="act"; LEARN="learn"; REST="rest"; SAFE="safe"

class SignalType(StrEnum):
    OBSERVATION="observation"; MEMORY="memory"; RESEARCH_EVENT="research_event"
    HUMAN_INPUT="human_input"; SYSTEM="system"; ERROR="error"

@dataclass(frozen=True)
class SensorySignal:
    signal_id:str; source:str; type:SignalType; content:dict
    salience:float=0.5; confidence:float=0.5
    timestamp:str=field(default_factory=lambda:datetime.now(timezone.utc).isoformat())

@dataclass(frozen=True)
class DriveState:
    curiosity:float=.5; coherence:float=.8; safety:float=1.0
    progress:float=.5; novelty:float=.5
    def clamp(self):
        c=lambda x:max(0.,min(1.,float(x)))
        return DriveState(*map(c,(self.curiosity,self.coherence,self.safety,self.progress,self.novelty)))

@dataclass(frozen=True)
class LifeState:
    phase:LifePhase=LifePhase.WAKE; energy:float=1.; arousal:float=.2
    integrity:float=1.; drives:DriveState=field(default_factory=DriveState)
    active_goal:str|None=None; last_action:str|None=None
    cycle:int=0

@dataclass(frozen=True)
class ActionIntent:
    action_id:str; action:str; target:str; rationale:str
    confidence:float; risk:float; requires_authorization:bool=True

@dataclass(frozen=True)
class LifeEvent:
    event_id:str; phase:LifePhase; event_type:str; payload:dict
    timestamp:str=field(default_factory=lambda:datetime.now(timezone.utc).isoformat())
