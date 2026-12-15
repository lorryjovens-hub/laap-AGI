from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

class MUGNodeKind(str,Enum):
    DOMAIN="domain"; CONCEPT="concept"; DEFINITION="definition"; THEOREM="theorem"; LEMMA="lemma"
    CONJECTURE="conjecture"; PROBLEM="problem"; COUNTEREXAMPLE="counterexample"; PROOF="proof"; ALGORITHM="algorithm"; SOURCE="source"

class MUGEdgeKind(str,Enum):
    CONTAINS="contains"; DEFINES="defines"; DEPENDS_ON="depends_on"; GENERALIZES="generalizes"; SPECIALIZES="specializes"
    IMPLIES="implies"; CONTRADICTS="contradicts"; PROVES="proves"; DISPROVES="disproves"; FORMALIZED_BY="formalized_by"
    SOURCED_FROM="sourced_from"; ANALOGOUS_TO="analogous_to"

@dataclass(frozen=True)
class MUGNode:
    node_id:str; kind:MUGNodeKind; label:str; canonical_id:str; status:str="proposed"; revision:str="1"

@dataclass(frozen=True)
class MUGEdge:
    source:str; target:str; kind:MUGEdgeKind; weight:float=1.0; revision:str="1"

class MathematicalUniverseGraph:
    def __init__(self): self.nodes={}; self.edges=[]
    def add_node(self,node): self.nodes[node.node_id]=node
    def add_edge(self,edge):
        if edge.source not in self.nodes or edge.target not in self.nodes: raise KeyError("MUG edge endpoints must exist")
        self.edges.append(edge)
    def neighbors(self,node_id,depth=1,limit=100):
        if node_id not in self.nodes: return ()
        if depth<0 or depth>5: raise ValueError("depth must be between 0 and 5")
        seen={node_id}; frontier={node_id}
        for _ in range(depth):
            nxt=set()
            for e in self.edges:
                if e.source in frontier: nxt.add(e.target)
                if e.target in frontier: nxt.add(e.source)
            nxt-=seen; seen|=nxt; frontier=nxt
        return tuple(sorted((self.nodes[n] for n in seen if n!=node_id),key=lambda x:x.node_id)[:limit])
    def edges_for(self,node_ids,limit=500):
        ids=set(node_ids)
        return tuple(sorted((e for e in self.edges if e.source in ids and e.target in ids),key=lambda e:(e.source,e.target,e.kind.value))[:limit])
