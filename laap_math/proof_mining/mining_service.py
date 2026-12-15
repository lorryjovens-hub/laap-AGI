from __future__ import annotations
from .models import ProofArtifact,ProofPattern,pattern_fingerprint
from .parser import ProofParser
from .strategy_miner import ProofStrategyMiner
from .technique_miner import ProofTechniqueMiner
from .dependency_graph import ProofDependencyGraph
class ProofMiningService:
    def __init__(self,parser=None,strategy_miner=None,technique_miner=None):
        self.parser=parser or ProofParser(); self.strategy_miner=strategy_miner or ProofStrategyMiner(); self.technique_miner=technique_miner or ProofTechniqueMiner()
        self.patterns={}
    def mine(self,artifact:ProofArtifact):
        claims,nodes=self.parser.parse(artifact)
        graph=ProofDependencyGraph(); graph.add_nodes(nodes); graph.infer_sequential(artifact.artifact_id)
        strategies=self.strategy_miner.mine(nodes); techniques=self.technique_miner.mine(nodes)
        ss=tuple(x.value for x,_ in strategies if x.value!="unknown"); ts=tuple(x.value for x,_ in techniques if x.value!="unknown")
        confidence=min(1.,.25+sum(v for _,v in strategies)*.35+sum(v for _,v in techniques)*.4)
        rationale=tuple([f"strategy:{x.value}:{v:.3f}" for x,v in strategies[:4]]+[f"technique:{x.value}:{v:.3f}" for x,v in techniques[:6]])
        fp=pattern_fingerprint(artifact.artifact_id,ss,ts)
        pattern=ProofPattern("pattern_"+fp[:24],artifact.artifact_id,ss,ts,len(nodes),len(graph.edges),confidence,rationale,fp)
        self.patterns[pattern.pattern_id]=pattern
        return {"artifact":artifact,"claims":claims,"nodes":nodes,"graph":graph,"pattern":pattern}
