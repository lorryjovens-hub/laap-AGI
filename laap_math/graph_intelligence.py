"""Graph intelligence primitives: paths, consistency checks and versioned change events."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Iterable

@dataclass(frozen=True)
class GraphPath:
    nodes: tuple[str, ...]
    relations: tuple[str, ...]
    length: int

@dataclass(frozen=True)
class GraphIssue:
    code: str
    message: str
    source_id: str | None = None
    target_id: str | None = None

@dataclass(frozen=True)
class GraphChange:
    sequence: int
    operation: str
    object_id: str
    payload_hash: str

class GraphIntelligence:
    """Deterministic read-side algorithms over graph rows.

    This layer never upgrades mathematical truth status; it only computes
    structural evidence and derived navigation.
    """
    def shortest_path(self, start: str, target: str, edges: Iterable[dict],
                      max_depth: int = 8) -> GraphPath | None:
        if start == target:
            return GraphPath((start,), (), 0)
        adjacency: dict[str, list[tuple[str, str]]] = {}
        for e in edges:
            adjacency.setdefault(e["source_id"], []).append((e["target_id"], e["relation"]))
        queue=[(start,(start,),())]
        seen={start}
        while queue:
            node,nodes,rels=queue.pop(0)
            if len(rels) >= max_depth:
                continue
            for nxt,rel in sorted(adjacency.get(node, []), key=lambda x:(x[0],x[1])):
                if nxt in seen:
                    continue
                path_nodes=nodes+(nxt,)
                path_rels=rels+(rel,)
                if nxt == target:
                    return GraphPath(path_nodes,path_rels,len(path_rels))
                seen.add(nxt)
                queue.append((nxt,path_nodes,path_rels))
        return None

    def consistency(self, nodes: Iterable[str], edges: Iterable[dict]) -> tuple[GraphIssue,...]:
        node_set=set(nodes)
        issues=[]
        for e in edges:
            if e["source_id"] not in node_set:
                issues.append(GraphIssue("DANGLING_SOURCE","edge source is missing",e["source_id"],e["target_id"]))
            if e["target_id"] not in node_set:
                issues.append(GraphIssue("DANGLING_TARGET","edge target is missing",e["source_id"],e["target_id"]))
            if not 0.0 <= float(e.get("confidence",1.0)) <= 1.0:
                issues.append(GraphIssue("INVALID_CONFIDENCE","edge confidence outside [0,1]",e["source_id"],e["target_id"]))
        return tuple(issues)

    @staticmethod
    def payload_hash(payload: dict) -> str:
        return sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
