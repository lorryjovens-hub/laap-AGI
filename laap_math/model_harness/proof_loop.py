from __future__ import annotations
from dataclasses import dataclass
from .models import MathModelSpec, MathTaskType, ModelRequest, ModelResponse
from .runtime import MathModelRuntime
from .verifier import VerificationResult, VerificationStatus, Verifier

@dataclass(frozen=True)
class ProofAttempt:
    attempt: int
    response: ModelResponse
    verification: VerificationResult

@dataclass(frozen=True)
class ProofLoopResult:
    status: VerificationStatus
    attempts: tuple[ProofAttempt,...]

class LeanProofLoop:
    """Bounded generate -> verify -> repair loop. Verification is external and authoritative."""
    def __init__(self, runtime: MathModelRuntime, verifier: Verifier, max_attempts: int=3):
        if max_attempts < 1: raise ValueError("max_attempts must be positive")
        self.runtime=runtime; self.verifier=verifier; self.max_attempts=max_attempts

    async def run(self, objective: str, formal_system: str="lean4", preferred: str|None=None) -> ProofLoopResult:
        attempts=[]
        prompt=objective
        for n in range(1,self.max_attempts+1):
            request=ModelRequest(MathTaskType.PROOF_SEARCH if n==1 else MathTaskType.PROOF_REPAIR,prompt,formal_system=formal_system)
            result=await self.runtime.generate(request,preferred)
            verification=await self.verifier.verify(source=result.response.text,formal_system=formal_system)
            attempts.append(ProofAttempt(n,result.response,verification))
            if verification.status is VerificationStatus.VERIFIED:
                return ProofLoopResult(VerificationStatus.VERIFIED,tuple(attempts))
            diagnostics="; ".join(verification.diagnostics[-8:])
            prompt=(objective+"\nPrevious candidate:\n"+result.response.text+
                    "\nVerifier diagnostics:\n"+diagnostics+
                    "\nRepair the candidate and return only the next formal proof.")
        return ProofLoopResult(VerificationStatus.FAILED,tuple(attempts))
