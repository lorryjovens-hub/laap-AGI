from dataclasses import dataclass, field
import time
@dataclass(slots=True)
class MemoryItem:
    memory_id: str
    kind: str
    content: dict
    importance: float=0.5
    created_at: float=field(default_factory=time.time)
class MemoryFabric:
    def __init__(self): self._items={}
    def commit(self,item): self._items[item.memory_id]=item; return item
    def get(self,memory_id): return self._items[memory_id]
    def query(self,kind=None,limit=20):
        values=list(self._items.values()); values=[x for x in values if not kind or x.kind==kind]; return sorted(values,key=lambda x:x.importance,reverse=True)[:limit]
