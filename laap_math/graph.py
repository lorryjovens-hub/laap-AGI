"""Reference in-memory Mathematical Universe Graph."""
from __future__ import annotations
from collections import defaultdict
from .models import MathEdge, MathEntity
from .ontology import validate_relation

class MathematicalUniverseGraph:
    def __init__(self) -> None:
        self.entities: dict[str, MathEntity] = {}
        self.out_edges: dict[str, list[MathEdge]] = defaultdict(list)
        self.in_edges: dict[str, list[MathEdge]] = defaultdict(list)

    def add_entity(self, entity: MathEntity) -> MathEntity:
        if entity.id in self.entities:
            raise ValueError(f"Entity already exists: {entity.id}")
        self.entities[entity.id] = entity
        return entity

    def upsert_entity(self, entity: MathEntity) -> MathEntity:
        self.entities[entity.id] = entity
        return entity

    def add_edge(self, edge: MathEdge) -> MathEdge:
        validate_relation(edge.relation)
        if edge.source not in self.entities or edge.target not in self.entities:
            raise KeyError("Both edge endpoints must exist in the graph")
        self.out_edges[edge.source].append(edge)
        self.in_edges[edge.target].append(edge)
        return edge

    def neighbors(self, entity_id: str, relation: str | None = None) -> list[MathEntity]:
        edges = self.out_edges.get(entity_id, [])
        if relation:
            edges = [e for e in edges if e.relation == relation]
        return [self.entities[e.target] for e in edges]

    def subgraph(self, entity_id: str, depth: int = 1) -> dict[str, MathEntity]:
        if entity_id not in self.entities:
            return {}
        seen={entity_id}; frontier={entity_id}
        for _ in range(max(0, depth)):
            nxt=set()
            for node in frontier:
                nxt.update(e.target for e in self.out_edges.get(node, []))
            nxt -= seen
            seen |= nxt
            frontier = nxt
        return {k:self.entities[k] for k in seen}
