"""Literature federation contracts for mathematical research."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterable, Protocol

@dataclass(frozen=True, slots=True)
class LiteratureRecord:
    id: str
    title: str
    abstract: str = ""
    authors: tuple[str,...] = ()
    year: int|None = None
    venue: str|None = None
    doi: str|None = None
    url: str|None = None
    source: str = "unknown"
    license: str|None = None
    topics: tuple[str,...] = ()
    metadata: dict[str,str] = field(default_factory=dict)

class LiteratureConnector(Protocol):
    source_id: str
    def search(self, query:str, limit:int=20)->Iterable[LiteratureRecord]: ...

class MemoryLiterature:
    def __init__(self)->None: self.records:dict[str,LiteratureRecord]={}
    def upsert(self, record:LiteratureRecord)->None: self.records[record.id]=record
    def search(self, query:str, limit:int=20)->list[LiteratureRecord]:
        terms={x.lower() for x in query.split() if x}
        scored=[]
        for r in self.records.values():
            hay=(r.title+" "+r.abstract+" "+" ".join(r.topics)).lower()
            score=sum(t in hay for t in terms)
            if score: scored.append((score,r))
        return [r for _,r in sorted(scored,key=lambda x:x[0],reverse=True)[:limit]]
