"""Retrieval contracts specialized for formal mathematics."""
from __future__ import annotations
from dataclasses import dataclass
from .formal.graph import ProofDependencyGraph

@dataclass(frozen=True, slots=True)
class TheoremHit:
    declaration_id:str
    name:str
    statement:str
    score:float
    proof_status:str
    dependencies:int

class TheoremRetriever:
    def __init__(self, graph:ProofDependencyGraph)->None: self.graph=graph
    def search(self, query:str, limit:int=20)->list[TheoremHit]:
        terms={x.lower() for x in query.split() if x}
        hits=[]
        for d in self.graph.nodes.values():
            hay=(d.name+" "+d.statement+" "+" ".join(d.metadata.values())).lower()
            score=sum(t in hay for t in terms)
            if score:
                hits.append(TheoremHit(d.declaration_id,d.name,d.statement,float(score),d.proof_status.value,len(d.dependencies)))
        return sorted(hits,key=lambda x:(-x.score,x.name))[:limit]
