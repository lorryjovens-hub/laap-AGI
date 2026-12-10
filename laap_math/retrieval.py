"""Backward-compatible hybrid retrieval facade."""
from __future__ import annotations
from dataclasses import dataclass
from .models import MathEntity
from .graph import MathematicalUniverseGraph
from .rag import GraphRAG

@dataclass(slots=True)
class RetrievalHit:
    entity: MathEntity
    score: float
    channels: tuple[str,...]
    reason: str = ""

class HybridRetriever:
    def __init__(self, graph:MathematicalUniverseGraph)->None:
        self.graph=graph; self.rag=GraphRAG(graph)
    def lexical(self, query:str, limit:int=20)->list[RetrievalHit]:
        return [RetrievalHit(self.graph.entities[h.entity_id],h.score,h.channels,"lexical/vector") for h in self.rag.index.search(query,limit) if h.entity_id in self.graph.entities]
    def expand(self, hits:list[RetrievalHit], depth:int=1)->list[RetrievalHit]:
        seen={h.entity.id:h for h in hits}
        for h in hits:
            for e in self.graph.subgraph(h.entity.id,depth).values():
                seen.setdefault(e.id,RetrievalHit(e,h.score*0.5,("graph",),"graph expansion"))
        return sorted(seen.values(),key=lambda x:x.score,reverse=True)
    def search(self, query:str, limit:int=20, expand_graph:bool=True)->list[RetrievalHit]:
        hits=self.rag.search(query,limit) if expand_graph else self.lexical(query,limit)
        return [RetrievalHit(self.graph.entities[h.entity_id],h.score,h.channels," + ".join(h.channels)) for h in hits if h.entity_id in self.graph.entities]
