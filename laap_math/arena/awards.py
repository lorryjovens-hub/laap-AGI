from __future__ import annotations
from dataclasses import dataclass
@dataclass(frozen=True)
class Award:
    award_id:str
    title:str
    year:int
    recipient_ids:tuple[str,...]
    evidence_refs:tuple[str,...]
@dataclass
class AwardRegistry:
    awards:dict[str,Award]
    def __init__(self): self.awards={}
    def nominate(self,a:Award)->None:
        if not a.recipient_ids or not a.evidence_refs: raise ValueError("award requires recipients and evidence")
        self.awards[a.award_id]=a
