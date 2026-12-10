from __future__ import annotations
from .models import ResearchMemoryItem, ResearchTrajectory

class ResearchMemoryStore:
    def __init__(self): self._items:dict[str,ResearchMemoryItem]={}
    def put(self,item:ResearchMemoryItem)->None: self._items[item.id]=item
    def get(self,item_id:str)->ResearchMemoryItem|None: return self._items.get(item_id)
    def trajectory(self,run_id:str,problem_id:str="",objective:str="")->ResearchTrajectory:
        items=tuple(x for x in self._items.values() if x.run_id==run_id)
        return ResearchTrajectory(run_id,problem_id,objective,items)
    def list(self,run_id:str|None=None)->list[ResearchMemoryItem]:
        return [x for x in self._items.values() if run_id is None or x.run_id==run_id]
