from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
class SponsorshipStatus(StrEnum):
    PLEDGED="pledged"; FUNDED="funded"; RELEASED="released"; CANCELLED="cancelled"
@dataclass(frozen=True)
class Sponsorship:
    sponsorship_id:str
    problem_id:str
    sponsor_id:str
    amount_cents:int
    status:SponsorshipStatus=SponsorshipStatus.PLEDGED
@dataclass
class SponsorshipLedger:
    records:dict[str,Sponsorship]
    def __init__(self): self.records={}
    def pledge(self,s:Sponsorship)->None:
        if s.amount_cents<=0: raise ValueError("amount must be positive")
        self.records[s.sponsorship_id]=s
    def transition(self,sponsorship_id:str,status:SponsorshipStatus)->Sponsorship:
        old=self.records[sponsorship_id]
        allowed={SponsorshipStatus.PLEDGED:{SponsorshipStatus.FUNDED,SponsorshipStatus.CANCELLED},SponsorshipStatus.FUNDED:{SponsorshipStatus.RELEASED,SponsorshipStatus.CANCELLED},SponsorshipStatus.RELEASED:set(),SponsorshipStatus.CANCELLED:set()}
        if status not in allowed[old.status]: raise ValueError("invalid sponsorship transition")
        new=Sponsorship(old.sponsorship_id,old.problem_id,old.sponsor_id,old.amount_cents,status)
        self.records[sponsorship_id]=new; return new
