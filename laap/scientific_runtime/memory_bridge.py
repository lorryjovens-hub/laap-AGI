from __future__ import annotations
from typing import Any
class ScientificMemoryBridge:
    def __init__(self,memory): self.memory=memory
    def remember_cycle(self,cycle):
        for q in cycle.questions:
            self.memory.remember({"kind":"problem","content":q.statement,"source":"scientific_cycle","id":q.question_id})
        for e in cycle.events:
            if e.get("type","").startswith("evidence."):
                self.memory.remember({"kind":"evidence","content":str(e),"source":"scientific_cycle","id":f"{cycle.cycle_id}:{e.get('evidence_id','unknown')}"})
