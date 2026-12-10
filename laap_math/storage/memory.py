"""Reference persistence adapter used by tests and local development."""
from __future__ import annotations
from collections import defaultdict
from ..models import MathEdge, MathEntity

class MemoryStore:
    def __init__(self) -> None:
        self.entities: dict[str, MathEntity] = {}
        self.edges: dict[str, list[MathEdge]] = defaultdict(list)

    def put_entity(self, entity: MathEntity) -> None:
        self.entities[entity.id] = entity

    def get_entity(self, entity_id: str) -> MathEntity | None:
        return self.entities.get(entity_id)

    def iter_entities(self):
        return self.entities.values()

    def put_edge(self, edge: MathEdge) -> None:
        self.edges[edge.source].append(edge)

    def outgoing(self, entity_id: str, relation: str | None = None):
        edges=self.edges.get(entity_id, ())
        return (e for e in edges if relation is None or e.relation == relation)
