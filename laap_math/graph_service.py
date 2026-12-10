"""Read-side graph service for APIs, RAG and research agents."""
from __future__ import annotations
from .graph_store import PostgresGraphStore

class GraphQueryService:
    def __init__(self, store: PostgresGraphStore) -> None:
        self.store = store

    def neighborhood(self, canonical_id: str, depth: int = 1) -> list[dict]:
        if depth < 0 or depth > 8:
            raise ValueError("depth must be between 0 and 8")
        seen={canonical_id}; frontier={canonical_id}; rows=[]
        for _ in range(depth):
            nxt=set()
            for node in frontier:
                for edge in self.store.neighbors(node):
                    rows.append(edge)
                    target=edge["target_id"] if edge["source_id"]==node else edge["source_id"]
                    if target not in seen:
                        seen.add(target); nxt.add(target)
            frontier=nxt
        return rows

    def dependencies(self, canonical_id: str, depth: int = 1) -> list[dict]:
        return self.neighborhood(canonical_id, depth)
