from __future__ import annotations
from typing import Any
class EvidencePromotionBridge:
    def __init__(self,evidence_kernel,capability_ledger): self.evidence_kernel=evidence_kernel; self.capability_ledger=capability_ledger
    def promote(self,evidence:dict[str,Any])->dict[str,Any]:
        result=self.evidence_kernel.verify(evidence)
        if not result.accepted: return {"accepted":False,"reasons":list(result.reasons)}
        return {"accepted":True,"digest":result.digest}
