from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .events import ResearchEventStore

@dataclass(frozen=True)
class ReplaySnapshot:
    run_id:str
    event_count:int
    event_types:tuple[str,...]
    payloads:tuple[dict[str,Any],...]

class ResearchReplay:
    def __init__(self,events:ResearchEventStore): self.events=events
    def snapshot(self,run_id:str)->ReplaySnapshot:
        events=self.events.list(run_id)
        return ReplaySnapshot(run_id,len(events),tuple(e.event_type for e in events),tuple(e.payload for e in events))
