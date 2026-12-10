from __future__ import annotations
from typing import Any
from ..graph import MathematicalUniverseGraph
from ..retrieval import HybridRetriever
from ..research_memory import ResearchMemoryStore
from ..formal.graph import ProofDependencyGraph
from ..theorem_retrieval import TheoremRetriever
from ..literature import MemoryLiterature
from .schemas import SearchRequest, SearchResponse

class ResearchAPIService:
    def __init__(self, graph: MathematicalUniverseGraph, memory: ResearchMemoryStore|None=None,
                 formal_graph: ProofDependencyGraph|None=None, literature:MemoryLiterature|None=None) -> None:
        self.graph=graph; self.memory=memory; self.retriever=HybridRetriever(graph)
        self.formal_graph=formal_graph or ProofDependencyGraph()
        self.theorem_retriever=TheoremRetriever(self.formal_graph)
        self.literature=literature or MemoryLiterature()
    def search(self, request:SearchRequest)->SearchResponse:
        hits=self.retriever.search(request.query,request.limit,request.expand_graph)
        return SearchResponse(hits=[{"entity_id":h.entity.id,"name":h.entity.name,"entity_type":h.entity.type.value,
            "status":h.entity.status.value,"score":h.score,"reason":h.reason,"channels":list(h.channels)} for h in hits])
    def entity(self, entity_id:str)->dict[str,Any]|None:
        entity=self.graph.entities.get(entity_id)
        if entity is None:return None
        neighbors=[{"id":e.id,"name":e.name,"type":e.type.value} for e in self.graph.subgraph(entity_id,1).values() if e.id!=entity_id]
        return {"id":entity.id,"type":entity.type.value,"name":entity.name,"statement":entity.statement,
                "status":entity.status.value,"metadata":entity.metadata,"source_ids":entity.source_ids,"neighbors":neighbors}
    def theorem_search(self,q:str,limit:int=20)->list[dict[str,Any]]:
        return [{"declaration_id":h.declaration_id,"name":h.name,"statement":h.statement,"score":h.score,
                 "proof_status":h.proof_status,"dependencies":h.dependencies} for h in self.theorem_retriever.search(q,limit)]
    def literature_search(self,q:str,limit:int=20)->list[dict[str,Any]]:
        return [{"id":r.id,"title":r.title,"abstract":r.abstract,"authors":list(r.authors),"year":r.year,
                 "venue":r.venue,"doi":r.doi,"url":r.url,"source":r.source,"license":r.license,
                 "topics":list(r.topics),"metadata":r.metadata} for r in self.literature.search(q,limit)]
