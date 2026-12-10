from __future__ import annotations
import asyncio, tempfile
from pathlib import Path
from .worker import LeanWorker
from ..models import VerificationResult, VerificationStatus

class SandboxedLeanWorker(LeanWorker):
    """Execution boundary. No network access is assumed; command is explicit and timeout-bound."""
    async def verify(self,artifact:str)->VerificationResult:
        if not artifact.strip(): return VerificationResult(VerificationStatus.FAILED,"lean","empty artifact")
        with tempfile.TemporaryDirectory(prefix="laap-lean-") as td:
            path=Path(td)/"Main.lean"; path.write_text(artifact,encoding="utf-8")
            cmd=self.lean_cmd.split()+[str(path)]
            try:
                proc=await asyncio.create_subprocess_exec(*cmd,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,cwd=td)
                out,err=await asyncio.wait_for(proc.communicate(),self.timeout)
            except FileNotFoundError:
                return VerificationResult(VerificationStatus.UNSUPPORTED,"lean","Lean executable not installed")
            except asyncio.TimeoutError:
                return VerificationResult(VerificationStatus.FAILED,"lean","Lean verification timed out")
            status=VerificationStatus.KERNEL_VERIFIED if proc.returncode==0 else VerificationStatus.FAILED
            return VerificationResult(status,"lean","kernel execution completed",{"returncode":proc.returncode,"stdout":out.decode(errors="replace")[-12000:],"stderr":err.decode(errors="replace")[-12000:]})
