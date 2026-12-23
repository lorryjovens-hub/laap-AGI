from __future__ import annotations
from dataclasses import dataclass
from .models import ProofPattern
from ..mug import MathematicalUniverseGraph,MUGNode,MUGEdge,MUGNodeKind,MUGEdgeKind
@dataclass(frozen=True)
class MUGProjection:
    pattern_node_id:str; strategy_node_ids:tuple[str,...]; technique_node_ids:tuple[str,...]
class ProofMUGProjector:
    def project(self,graph:MathematicalUniverseGraph,pattern:ProofPattern)->MUGProjection:
        root=f"proof-pattern:{pattern.pattern_id}"
        graph.add_node(MUGNode(root,MUGNodeKind.PROOF,pattern.artifact_id,pattern.pattern_id,"proposed"))
        ss=[]
        for s in pattern.strategies:
            nid=f"proof-strategy:{s}"
            if nid not in graph.nodes: graph.add_node(MUGNode(nid,MUGNodeKind.CONCEPT,s,nid,"proposed"))
            graph.add_edge(MUGEdge(root,nid,MUGEdgeKind.SOURCED_FROM,1.0)); ss.append(nid)
        ts=[]
        for t in pattern.techniques:
            nid=f"proof-technique:{t}"
            if nid not in graph.nodes: graph.add_node(MUGNode(nid,MUGNodeKind.CONCEPT,t,nid,"proposed"))
            graph.add_edge(MUGEdge(root,nid,MUGEdgeKind.ANALOGOUS_TO,1.0)); ts.append(nid)
        return MUGProjection(root,tuple(ss),tuple(ts))
