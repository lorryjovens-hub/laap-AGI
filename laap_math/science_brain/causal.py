from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict

@dataclass(frozen=True)
class CausalEdge:
    source_id:str; target_id:str; relation:str; confidence:float; evidence_ids:tuple[str,...]=()

class CapabilityCausalGraph:
    """Typed causal/provenance graph from mathematics to measurable capability."""
    RELATIONS={"informs","induces","implements","benchmarks","supports","contradicts"}
    def __init__(self): self.nodes={}; self.edges=[]
    def add_node(self,node_id,kind,label=None,metadata=None):
        self.nodes[node_id]={"id":node_id,"kind":kind,"label":label or node_id,"metadata":metadata or {}}
        return self.nodes[node_id]
    def add_edge(self,source_id,target_id,relation,confidence,evidence_ids=()):
        if relation not in self.RELATIONS: raise ValueError("unsupported causal relation")
        if source_id not in self.nodes or target_id not in self.nodes: raise KeyError("causal graph node missing")
        edge=CausalEdge(source_id,target_id,relation,max(0.0,min(1.0,float(confidence))),tuple(evidence_ids))
        self.edges.append(edge); return edge
    def downstream(self,node_id):
        out=[]; frontier=[node_id]; seen=set()
        while frontier:
            current=frontier.pop()
            for e in self.edges:
                if e.source_id==current and e.target_id not in seen:
                    seen.add(e.target_id); out.append(self.nodes[e.target_id]); frontier.append(e.target_id)
        return out
    def explain(self,node_id):
        return {"node":self.nodes.get(node_id),"downstream":self.downstream(node_id),
                "edges":[e.__dict__ for e in self.edges if e.source_id==node_id or e.target_id==node_id]}
