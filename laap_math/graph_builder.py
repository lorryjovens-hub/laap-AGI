"""Build the canonical mathematical graph from normalized records."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping
from .graph_resolution import EntityResolver
from .graph_store import GraphEdge, GraphNode

TYPE_MAP = {"theorem":"theorem","lemma":"theorem","conjecture":"conjecture","problem":"problem","paper":"paper","proof":"proof","definition":"definition","object":"object","structure":"structure","property":"property"}

@dataclass(frozen=True)
class GraphBuildResult:
    canonical_id: str | None
    created: bool
    ambiguous: bool
    edges_created: int

class GraphBuilder:
    def __init__(self, resolver: EntityResolver | None = None) -> None:
        self.resolver = resolver or EntityResolver()

    def node_from_record(self, record) -> GraphNode:
        payload = dict(record.payload)
        kind = TYPE_MAP.get(record.record_type.lower(), "object")
        return GraphNode(record.canonical_id, kind, str(payload.get("name") or payload.get("title") or record.external_id),
                         str(payload.get("statement") or payload.get("abstract") or ""), str(payload.get("status") or "proposed"), payload)

    def edges_from_record(self, record) -> tuple[GraphEdge, ...]:
        payload = dict(record.payload)
        edges: list[GraphEdge] = []
        for rel, field in (("cites","cites"),("depends_on","dependencies"),("proves","proves"),("generalizes","generalizes"),("specializes","specializes"),("contradicts","contradicts")):
            values = payload.get(field, [])
            if isinstance(values, str): values = [values]
            if isinstance(values, list):
                for target in values:
                    if target:
                        edges.append(GraphEdge(record.canonical_id, rel, str(target), 1.0, record.provenance_hash))
        return tuple(edges)

    def build(self, record, existing: Mapping[str, Mapping[str, Any]]) -> tuple[GraphBuildResult, GraphNode, tuple[GraphEdge,...]]:
        resolution = self.resolver.resolve(record.record_type, record.payload, existing)
        if resolution.ambiguous:
            return GraphBuildResult(None, False, True, 0), self.node_from_record(record), ()
        canonical = resolution.canonical_id or record.canonical_id
        node = self.node_from_record(record)
        if canonical != node.canonical_id:
            node = GraphNode(canonical,node.record_type,node.name,node.statement,node.status,node.payload)
        edges = self.edges_from_record(record)
        return GraphBuildResult(canonical, resolution.canonical_id is None, False, len(edges)), node, edges
