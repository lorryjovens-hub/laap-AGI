from __future__ import annotations
from .lean_parser import LeanProofParser
from .models import ProofArtifact,ProofPattern,pattern_fingerprint
from .strategy_miner import ProofStrategyMiner
from .technique_miner import ProofTechniqueMiner
class LeanProofMiningService:
    def __init__(self):
        self.parser=LeanProofParser(); self.strategy=ProofStrategyMiner(); self.technique=ProofTechniqueMiner()
    def mine(self,artifact:ProofArtifact):
        if artifact.formal_system and artifact.formal_system.lower()!="lean": raise ValueError("requires Lean artifact")
        parsed=self.parser.parse(artifact.artifact_id,artifact.text)
        strategies=self.strategy.mine(parsed.nodes); techniques=self.technique.mine(parsed.nodes)
        ss=tuple(x.value for x,_ in strategies if x.value!="unknown"); ts=tuple(x.value for x,_ in techniques if x.value!="unknown")
        fp=pattern_fingerprint(artifact.artifact_id,ss,ts)
        confidence=min(1.,.30+sum(v for _,v in strategies)*.30+sum(v for _,v in techniques)*.40)
        pattern=ProofPattern("lean-pattern_"+fp[:24],artifact.artifact_id,ss,ts,len(parsed.nodes),len(parsed.edges),confidence,
            tuple([f"strategy:{x.value}:{v:.3f}" for x,v in strategies[:5]]+[f"technique:{x.value}:{v:.3f}" for x,v in techniques[:8]]),fp)
        return {"artifact":artifact,"lean":parsed,"pattern":pattern,"kernel_verified":False}
