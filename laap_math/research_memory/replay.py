from __future__ import annotations
from .models import MemoryKind, ResearchMemoryItem, ResearchTrajectory
from .store import ResearchMemoryStore

class ResearchMemoryReplay:
    def __init__(self,store:ResearchMemoryStore): self.store=store
    def trajectory(self,run_id:str,problem_id:str="",objective:str="")->ResearchTrajectory:
        return self.store.trajectory(run_id,problem_id,objective)
    def failures(self,run_id:str)->tuple[ResearchMemoryItem,...]:
        return tuple(x for x in self.store.list(run_id) if x.kind in {MemoryKind.FAILURE,MemoryKind.COUNTEREXAMPLE})
