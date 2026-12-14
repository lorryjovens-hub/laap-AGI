from __future__ import annotations
from dataclasses import dataclass,field
from typing import Any
import hashlib,json,time

@dataclass(frozen=True)
class MultimodalMemory:
    memory_id:str
    modality:str
    content:Any
    embedding_ref:str|None=None
    provenance:dict[str,Any]=field(default_factory=dict)
    created_at:float=field(default_factory=time.time)
    digest:str=""

class MultimodalMemoryStore:
    def __init__(self): self._items:list[MultimodalMemory]=[]
    def remember(self,modality:str,content:Any,provenance:dict[str,Any]|None=None,embedding_ref:str|None=None)->MultimodalMemory:
        raw=json.dumps({"m":modality,"c":content,"p":provenance or {}},sort_keys=True,default=str)
        digest=hashlib.sha256(raw.encode()).hexdigest()
        item=MultimodalMemory("mm:"+digest[:24],modality,content,embedding_ref,provenance or {},digest=digest)
        self._items.append(item); return item
    def recall(self,modality:str|None=None,limit:int=20)->list[MultimodalMemory]:
        items=[x for x in self._items if modality is None or x.modality==modality]
        return list(reversed(items[-limit:]))
