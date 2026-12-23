from __future__ import annotations
from dataclasses import dataclass
from .models import ProofPattern
from ..discovery_engine import KnowledgeGap,DiscoverySignal,DiscoveryStrategy
@dataclass(frozen=True)
class AnalogyCandidate:
    candidate_id:str; pattern_id:str; related_pattern_id:str; similarity:float; statement:str
class CrossProofAnalogyEngine:
    def __init__(self,threshold=.35):
        if not 0<=threshold<=1: raise ValueError("threshold must be in [0,1]")
        self.threshold=threshold
    def discover(self,pattern:ProofPattern,corpus,similarity_engine,limit=20):
        out=[]
        for score,other in similarity_engine.nearest(pattern,corpus,limit=limit*3):
            if score<self.threshold: continue
            cid=f"analogy_{pattern.pattern_id}_{other.pattern_id}"[:100]
            stmt=f"Investigate whether the proof strategy/technique pattern of {pattern.artifact_id} transfers to the result represented by {other.artifact_id}."
            out.append(AnalogyCandidate(cid,pattern.pattern_id,other.pattern_id,score,stmt))
        return tuple(out[:limit])
    def to_signals(self,candidates):
        gaps=tuple(KnowledgeGap(c.candidate_id,"proof_analogy",c.related_pattern_id,c.statement,source_ids=(c.pattern_id,c.related_pattern_id),metadata={"similarity":c.similarity}) for c in candidates)
        signals=tuple(DiscoverySignal("signal_"+c.candidate_id,DiscoveryStrategy.ANALOGY,(c.candidate_id,),c.statement,c.similarity,{"statement":c.statement,"novelty":min(1,c.similarity+.15),"information_gain":c.similarity,"formalizability":.6,"tractability":.5}) for c in candidates)
        return gaps,signals
