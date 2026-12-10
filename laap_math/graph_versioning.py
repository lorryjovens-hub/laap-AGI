"""Deterministic graph change log and snapshot hashing."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Iterable

@dataclass(frozen=True)
class GraphSnapshot:
    snapshot_id: str
    node_count: int
    edge_count: int
    graph_hash: str

class GraphVersioning:
    def snapshot(self, snapshot_id: str, nodes: Iterable[dict], edges: Iterable[dict]) -> GraphSnapshot:
        node_rows=sorted((dict(n) for n in nodes),key=lambda x:x.get("canonical_id",""))
        edge_rows=sorted((dict(e) for e in edges),key=lambda x:(x.get("source_id",""),x.get("relation",""),x.get("target_id","")))
        payload={"nodes":node_rows,"edges":edge_rows}
        digest=sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
        return GraphSnapshot(snapshot_id,len(node_rows),len(edge_rows),digest)
