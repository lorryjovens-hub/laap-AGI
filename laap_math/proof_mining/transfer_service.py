from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from .mathlib_graph import MathlibDeclaration
from .models import ProofPattern
from .transfer import ProofTransferEngine,TransferCandidate
from ..discovery_engine import DiscoverySignal,DiscoveryStrategy,KnowledgeGap

@dataclass(frozen=True)
class TransferDiscovery:
    transfer:TransferCandidate
    gap:KnowledgeGap
    signal:DiscoverySignal

class ProofTransferService:
    def __init__(self,engine:ProofTransferEngine|None=None): self.engine=engine or ProofTransferEngine()
    def discover(self,source:MathlibDeclaration,target:MathlibDeclaration,source_pattern:ProofPattern,target_pattern:ProofPattern|None=None)->TransferDiscovery:
        c=self.engine.propose(source,target,source_pattern,target_pattern)
        gap=KnowledgeGap(
            gap_id="gap_"+c.candidate_id[8:],kind="proof_transfer",
            subject=target.declaration_id,
            description=f"Investigate whether the proof structure of {source.name} transfers to {target.name}.",
            source_ids=(source.declaration_id,target.declaration_id),
            metadata={"transfer_candidate_id":c.candidate_id,"transfer_score":c.transfer_score,"requires_formal_verification":True})
        signal=DiscoverySignal(
            signal_id="signal_"+c.candidate_id[8:],strategy=DiscoveryStrategy.ANALOGY,
            subject_ids=(gap.gap_id,),description=gap.description,strength=c.transfer_score,
            metadata={"provenance":(source.declaration_id,target.declaration_id),"statement":gap.description,
                      "formalizability":min(1.0,.5+c.structural_score*.5),"tractability":min(1.0,.5+c.transfer_score*.5)})
        return TransferDiscovery(c,gap,signal)
