from __future__ import annotations
from typing import Any
from ..graph import MathematicalUniverseGraph
from ..retrieval import HybridRetriever
from ..research_memory import ResearchMemoryStore
from .schemas import SearchRequest, SearchResponse

class ResearchAPIService:
    def __init__(self, graph: MathematicalUniverseGraph, memory: ResearchMemoryStore|None=None) -> None:
        self.graph=graph; self.memory=memory; self.retriever=HybridRetriever(graph)
    def search(self, request:SearchRequest)->SearchResponse:
        hits=self.retriever.search(request.query,limit=request.limit)
        return SearchResponse(hits=[{
            "entity_id": h.entity.id,
            "name": h.entity.name,
            "entity_type": h.entity.type.value,
            "status": h.entity.status.value,
            "score": h.score,
            "reason": h.reason,
            "payload": {
                "statement": h.entity.statement,
                "metadata": h.entity.metadata,
                "sources": [
                    {"source_id": source_id, "kind": "canonical", "revision": "unknown"}
                    for source_id in sorted(h.entity.source_ids)
                ],
            },
        } for h in hits])
    def entity(self, entity_id:str)->dict[str,Any]|None:
        entity=self.graph.get_entity(entity_id)
        if entity is None:return None
        return {"id":entity.id,"type":entity.type.value,"name":entity.name,"statement":entity.statement,"status":entity.status.value,"metadata":entity.metadata,"source_ids":entity.source_ids}
