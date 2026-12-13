from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Mapping, Iterable
from .models import ProofPattern, ProofStrategy, ProofTechnique
from .mathlib_graph import MathlibDeclaration

@dataclass(frozen=True)
class TransferCandidate:
    candidate_id:str
    source_declaration_id:str
    target_declaration_id:str
    strategies:tuple[str,...]
    techniques:tuple[str,...]
    structural_score:float
    domain_score:float
    transfer_score:float
    rationale:tuple[str,...]=()
    metadata:Mapping[str,object]=field(default_factory=dict)

class ProofTransferEngine:
    """Finds reusable proof structures. It proposes transfer only; it never proves."""
    def propose(self, source:MathlibDeclaration, target:MathlibDeclaration,
                source_pattern:ProofPattern, target_pattern:ProofPattern|None=None)->TransferCandidate:
        ss=set(source_pattern.strategies); ts=set(source_pattern.techniques)
        if target_pattern:
            structural=(len(ss & set(target_pattern.strategies))+len(ts & set(target_pattern.techniques))) / max(1,len(ss|set(target_pattern.strategies))+len(ts|set(target_pattern.techniques)))
        else:
            structural=min(1.0,(len(ss)+len(ts))/6.0)
        name_tokens=lambda x:set(t.lower() for t in x.replace(".","_").split("_") if t)
        domain=len(name_tokens(source.name)&name_tokens(target.name))/max(1,len(name_tokens(source.name)|name_tokens(target.name)))
        transfer=max(0.0,min(1.0,0.70*structural+0.30*domain))
        payload={"source":source.declaration_id,"target":target.declaration_id,"strategies":sorted(ss),"techniques":sorted(ts)}
        cid="transfer_"+sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:24]
        return TransferCandidate(cid,source.declaration_id,target.declaration_id,tuple(sorted(ss)),tuple(sorted(ts)),round(structural,6),round(domain,6),round(transfer,6),
            ("proof-pattern overlap","domain-name overlap" if domain else "no lexical domain overlap"),
            {"verification_required":True,"proposed_only":True})

    def rank(self,candidates:Iterable[TransferCandidate],limit:int=50)->tuple[TransferCandidate,...]:
        return tuple(sorted(candidates,key=lambda x:(-x.transfer_score,x.candidate_id))[:limit])
