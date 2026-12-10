from __future__ import annotations
from ..models import VerificationResult, VerificationStatus
from ...sandbox import DockerSandbox
from .parser import parse_diagnostics
import hashlib, os

class LeanSandbox:
    """Run Lean in an isolated Docker container; host Lean execution is never used."""
    def __init__(self,sandbox:DockerSandbox|None=None):
        self.sandbox=sandbox or DockerSandbox(
            image=os.getenv("LAAP_LEAN_IMAGE","leanprover/lean4:latest"),
            timeout_seconds=float(os.getenv("LAAP_LEAN_TIMEOUT","60")))
    async def verify(self,artifact:str)->VerificationResult:
        if not artifact.strip(): return VerificationResult(VerificationStatus.FAILED,"lean","empty artifact")
        digest=hashlib.sha256(artifact.encode()).hexdigest()
        result=await self.sandbox.run(["lean","/workspace/Main.lean"],{"Main.lean":artifact})
        diagnostics=parse_diagnostics(result.stdout,result.stderr)
        evidence={"proof_hash":digest,"elapsed_seconds":result.elapsed_seconds,
                  "returncode":result.returncode,"timed_out":result.timed_out,
                  "stdout":result.stdout[-12000:],"stderr":result.stderr[-12000:]}
        if result.ok and not any(d.severity=="error" for d in diagnostics):
            return VerificationResult(VerificationStatus.KERNEL_VERIFIED,"lean","Lean kernel accepted artifact",evidence)
        message="; ".join(d.message for d in diagnostics) or result.stderr or "Lean verification failed"
        return VerificationResult(VerificationStatus.FAILED,"lean",message,evidence)
