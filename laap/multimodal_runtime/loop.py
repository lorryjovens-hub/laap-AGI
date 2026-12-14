from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Callable
from .perception import MultimodalPerception,PerceptionFrame
from .memory import MultimodalMemoryStore

@dataclass
class CognitiveLoop:
    perceive:MultimodalPerception
    memory:MultimodalMemoryStore
    cognition:Callable[[Any],Any]|None=None
    async def cycle(self,frames:list[PerceptionFrame])->dict[str,Any]:
        observation=self.perceive.fuse(frames)
        self.memory.remember("fused_observation",{"observation_id":observation.observation_id,"entities":observation.entities,"relations":observation.relations},
                             {"digest":observation.digest,"source_count":len(frames)})
        decision=self.cognition(observation) if self.cognition else {"status":"awaiting_cognitive_kernel"}
        return {"observation":observation,"decision":decision}
