from __future__ import annotations
from dataclasses import dataclass
from math import sqrt

@dataclass(frozen=True)
class VectorIndexMetadata:
    index_id: str
    model_id: str
    model_revision: str
    dimension: int
    namespace: str

@dataclass(frozen=True)
class VectorHit:
    object_id: str
    score: float

class MemoryVectorIndex:
    def __init__(self,metadata):
        self.metadata=metadata; self._vectors={}
    def upsert(self,object_id,vector):
        if len(vector)!=self.metadata.dimension: raise ValueError("vector dimension mismatch")
        self._vectors[object_id]=list(vector)
    @staticmethod
    def _cosine(a,b):
        na=sqrt(sum(x*x for x in a)); nb=sqrt(sum(x*x for x in b))
        return 0.0 if not na or not nb else sum(x*y for x,y in zip(a,b))/(na*nb)
    def search(self,vector,limit=10):
        if len(vector)!=self.metadata.dimension: raise ValueError("vector dimension mismatch")
        return sorted((VectorHit(k,self._cosine(vector,v)) for k,v in self._vectors.items()),key=lambda h:(-h.score,h.object_id))[:limit]
