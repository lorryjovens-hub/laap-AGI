"""Lean verification worker boundary; production execution must be sandboxed."""
from __future__ import annotations
from ..models import VerificationResult, VerificationStatus
class LeanWorker:
    def __init__(self, lean_cmd:str="lake env lean", timeout_seconds:float=30): self.lean_cmd=lean_cmd; self.timeout=timeout_seconds
    async def verify(self, artifact:str)->VerificationResult:
        if not artifact.strip(): return VerificationResult(VerificationStatus.FAILED,"lean","empty artifact")
        return VerificationResult(VerificationStatus.UNSUPPORTED,"lean","sandboxed Lean execution is not enabled in this build")
