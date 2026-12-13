from __future__ import annotations
from .models import ProofNode,ProofEdge
class ProofDependencyGraph:
    def __init__(self): self.nodes={}; self.edges=[]
    def add_nodes(self,nodes):
        for n in nodes:self.nodes[n.node_id]=n
    def add_edge(self,edge):
        if edge.source not in self.nodes or edge.target not in self.nodes: raise KeyError("proof edge endpoint missing")
        if edge.source==edge.target: raise ValueError("self dependency is invalid")
        if edge not in self.edges:self.edges.append(edge)
    def infer_sequential(self,artifact_id):
        nodes=sorted((n for n in self.nodes.values() if n.artifact_id==artifact_id),key=lambda n:(n.order,n.node_id))
        claims=[n for n in nodes if n.kind=="claim"]
        for i in range(1,len(claims)): self.add_edge(ProofEdge(claims[i-1].node_id,claims[i].node_id,"supports",.5))
    def dependencies(self,node_id,depth=2):
        if node_id not in self.nodes:return ()
        if not 0<=depth<=5:raise ValueError("depth must be 0..5")
        seen=set(); frontier={node_id}
        for _ in range(depth):
            nxt={e.source for e in self.edges if e.target in frontier}-seen
            seen|=nxt; frontier=nxt
        return tuple(sorted((self.nodes[x] for x in seen),key=lambda n:n.node_id))
    def digest(self):
        import hashlib,json
        p={"nodes":sorted((n.node_id,n.kind,n.text) for n in self.nodes.values()),"edges":sorted((e.source,e.target,e.relation,e.weight) for e in self.edges)}
        return hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":")).encode()).hexdigest()
