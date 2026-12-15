from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import copy, json
from typing import Iterable

class MutationKind(str, Enum):
    ADD_NODE="add_node"; ADD_EDGE="add_edge"; SET_STATUS="set_status"

@dataclass(frozen=True)
class MUGMutation:
    mutation_id: str
    kind: MutationKind
    actor: str
    payload: dict
    base_revision: str

@dataclass(frozen=True)
class MUGRevision:
    revision: str
    parent_revision: str | None
    graph_hash: str
    mutation_count: int

class MUGRuntime:
    """Transactional copy-on-write boundary for the canonical MUG."""
    def __init__(self, graph):
        self.graph=graph
        self.revisions: list[MUGRevision]=[]
        self.mutations: list[MUGMutation]=[]

    @staticmethod
    def _hash(graph):
        canonical=json.dumps({
            "nodes":[vars(n)|{"kind":n.kind.value} for n in sorted(graph.nodes.values(),key=lambda x:x.node_id)],
            "edges":[vars(e)|{"kind":e.kind.value} for e in sorted(graph.edges,key=lambda x:(x.source,x.target,x.kind.value,x.revision))]
        },sort_keys=True,separators=(",",":"))
        return sha256(canonical.encode()).hexdigest()

    def apply(self, mutations: Iterable[MUGMutation], revision: str) -> MUGRevision:
        mutations=list(mutations)
        if not revision.strip(): raise ValueError("revision must not be empty")
        current=self.revisions[-1].revision if self.revisions else ""
        if any(m.base_revision != current for m in mutations):
            raise ValueError("mutation base revision does not match current MUG revision")
        staged=copy.deepcopy(self.graph)
        from .mug import MUGNode,MUGEdge,MUGNodeKind,MUGEdgeKind
        for m in mutations:
            if not m.mutation_id.strip() or not m.actor.strip(): raise ValueError("mutation_id and actor are required")
            if m.kind is MutationKind.ADD_NODE:
                raw=m.payload.get("node")
                if not raw: raise ValueError("ADD_NODE requires node")
                staged.add_node(MUGNode(raw["node_id"],MUGNodeKind(raw["kind"]),raw["label"],raw["canonical_id"],raw.get("status","proposed"),raw.get("revision","1")))
            elif m.kind is MutationKind.ADD_EDGE:
                raw=m.payload.get("edge")
                if not raw: raise ValueError("ADD_EDGE requires edge")
                staged.add_edge(MUGEdge(raw["source"],raw["target"],MUGEdgeKind(raw["kind"]),raw.get("weight",1.0),raw.get("revision","1")))
            elif m.kind is MutationKind.SET_STATUS:
                node_id=m.payload["node_id"]
                if node_id not in staged.nodes: raise KeyError(node_id)
                old=staged.nodes[node_id]
                staged.nodes[node_id]=MUGNode(old.node_id,old.kind,old.label,old.canonical_id,m.payload["status"],old.revision)
            else: raise ValueError(f"unsupported mutation kind: {m.kind}")
        digest=self._hash(staged)
        parent=self.revisions[-1].revision if self.revisions else None
        result=MUGRevision(revision,parent,digest,len(mutations))
        self.graph.nodes=staged.nodes
        self.graph.edges=staged.edges
        self.revisions.append(result)
        self.mutations.extend(mutations)
        return result
