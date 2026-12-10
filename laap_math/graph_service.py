"""Read-side graph service for APIs, RAG and research agents."""
from __future__ import annotations

from .graph_store import PostgresGraphStore


class GraphQueryService:
    """Bounded, deterministic read API over the production graph store."""

    def __init__(self, store: PostgresGraphStore) -> None:
        self.store = store

    def neighborhood(self, canonical_id: str, depth: int = 1) -> list[dict]:
        if not canonical_id:
            raise ValueError("canonical_id must not be empty")
        if depth < 0 or depth > 8:
            raise ValueError("depth must be between 0 and 8")
        seen = {canonical_id}
        frontier = {canonical_id}
        rows: dict[tuple[str, str, str], dict] = {}
        for _ in range(depth):
            nxt = set()
            for node in sorted(frontier):
                for edge in self.store.neighbors(node):
                    key = (edge["source_id"], edge["relation"], edge["target_id"])
                    rows[key] = edge
                    target = edge["target_id"] if edge["source_id"] == node else edge["source_id"]
                    if target not in seen:
                        seen.add(target)
                        nxt.add(target)
            frontier = nxt
        return [rows[k] for k in sorted(rows)]

    def outgoing(self, canonical_id: str, relation: str | None = None) -> list[dict]:
        if not canonical_id:
            raise ValueError("canonical_id must not be empty")
        return self.store.neighbors(canonical_id, relation)

    def dependencies(self, canonical_id: str, depth: int = 1) -> list[dict]:
        return self.outgoing(canonical_id, "depends_on") if depth == 1 else self.neighborhood(canonical_id, depth)
