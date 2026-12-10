from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
from uuid import uuid4
from .mug import MathematicalUniverseGraph

@dataclass(frozen=True)
class MUGSnapshot:
    snapshot_id: str
    graph_revision: str
    graph_hash: str
    node_count: int
    edge_count: int

def snapshot_graph(graph: MathematicalUniverseGraph, graph_revision: str) -> MUGSnapshot:
    nodes = [
        {"node_id": n.node_id, "kind": n.kind.value, "label": n.label,
         "canonical_id": n.canonical_id, "status": n.status, "revision": n.revision}
        for n in sorted(graph.nodes.values(), key=lambda x: x.node_id)
    ]
    edges = [
        {"source": e.source, "target": e.target, "kind": e.kind.value,
         "weight": e.weight, "revision": e.revision}
        for e in sorted(graph.edges, key=lambda x: (x.source, x.target, x.kind.value, x.revision))
    ]
    payload = json.dumps({"graph_revision": graph_revision, "nodes": nodes, "edges": edges},
                         sort_keys=True, separators=(",", ":")).encode()
    return MUGSnapshot(uuid4().hex, graph_revision, sha256(payload).hexdigest(), len(nodes), len(edges))
