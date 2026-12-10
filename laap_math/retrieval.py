"""Provider-neutral hybrid retrieval primitives.

Production adapters can combine lexical search, vector search and graph
expansion without coupling the research model to one database vendor.
"""
from __future__ import annotations
from dataclasses import dataclass
from .models import MathEntity
from .graph import MathematicalUniverseGraph

@dataclass(slots=True)
class RetrievalHit:
    entity: MathEntity
    score: float
    channels: tuple[str, ...]

class HybridRetriever:
    def __init__(self, graph: MathematicalUniverseGraph) -> None:
        self.graph=graph

    def lexical(self, query: str, limit: int = 20) -> list[RetrievalHit]:
        terms={t.lower() for t in query.split() if t}
        hits=[]
        for entity in self.graph.entities.values():
            hay=f"{entity.name} {entity.statement}".lower()
            score=sum(1 for t in terms if t in hay)
            if score:
                hits.append(RetrievalHit(entity,float(score),("lexical",)))
        return sorted(hits,key=lambda h:h.score,reverse=True)[:limit]

    def expand(self, hits: list[RetrievalHit], depth: int = 1) -> list[RetrievalHit]:
        seen={h.entity.id:h for h in hits}
        for hit in hits:
            for entity in self.graph.subgraph(hit.entity.id,depth).values():
                if entity.id not in seen:
                    seen[entity.id]=RetrievalHit(entity,hit.score*0.5,("graph",))
        return sorted(seen.values(),key=lambda h:h.score,reverse=True)
