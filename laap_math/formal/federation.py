from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Iterable

class FormalSourceKind(StrEnum):
    LIBRARY="library"; BENCHMARK="benchmark"; CONJECTURE="conjecture"; PROJECT="project"; GENERATED="generated"

@dataclass(frozen=True)
class FormalSource:
    source_id: str
    name: str
    kind: FormalSourceKind
    repository: str = ""
    revision: str = ""
    license: str | None = None
    modules: tuple[str,...] = ()
    metadata: dict[str,str] = field(default_factory=dict)

class FormalSourceRegistry:
    def __init__(self,sources:Iterable[FormalSource]=()):
        self._sources={}
        for source in sources:self.register(source)
    def register(self,source:FormalSource)->None:
        if not source.source_id.strip(): raise ValueError("source_id is required")
        if not source.revision.strip(): raise ValueError("formal source revision must be immutable")
        self._sources[source.source_id]=source
    def get(self,source_id): return self._sources.get(source_id)
    def all(self): return tuple(self._sources[k] for k in sorted(self._sources))
    def by_kind(self,kind): return tuple(s for s in self.all() if s.kind==kind)
