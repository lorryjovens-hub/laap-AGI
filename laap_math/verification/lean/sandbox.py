from __future__ import annotations
from pathlib import Path
from ..models import VerificationResult, VerificationStatus
from ...sandbox import DockerSandbox
from .parser import parse_diagnostics
import hashlib, json, os

class LeanSandbox:
    """Production Lean verifier. Requires an immutable, prebuilt Lean+Mathlib image."""
    def __init__(self,sandbox:DockerSandbox|None=None,environment_lock:str|Path|None=None):
        lock=Path(environment_lock or os.getenv("LAAP_LEAN_ENV_LOCK","formal/lean/environment.lock"))
        data=json.loads(lock.read_text(encoding="utf-8"))
        image=os.getenv("LAAP_LEAN_IMAGE",data.get("lean_image",""))
        if "@sha256:" not in image:
            raise ValueError("LAAP_LEAN_IMAGE must be an immutable image reference: image@sha256:digest")
        expected=data.get("production_image_digest")
        if expected and image.split("@sha256:",1)[1] != expected:
            raise ValueError("LAAP_LEAN_IMAGE digest does not match environment.lock")
        self.environment=data
        self.project_root=lock.parent
        self.sandbox=sandbox or DockerSandbox(
            image=image, timeout_seconds=float(os.getenv("LAAP_LEAN_TIMEOUT","60")),
            memory=os.getenv("LAAP_LEAN_MEMORY","2g"), cpus=os.getenv("LAAP_LEAN_CPUS","2.0"),
            pids_limit=int(os.getenv("LAAP_LEAN_PIDS","256")))
    async def verify(self,artifact:str)->VerificationResult:
        if not artifact.strip(): return VerificationResult(VerificationStatus.FAILED,"lean","empty artifact")
        digest=hashlib.sha256(artifact.encode()).hexdigest()
        files={"Main.lean":artifact}
        for name in ("lakefile.toml","lake-manifest.json"):
            p=self.project_root/name
            if p.exists(): files[name]=p.read_text(encoding="utf-8")
        result=await self.sandbox.run(["lake","env","lean","/workspace/Main.lean"],files)
        diagnostics=parse_diagnostics(result.stdout,result.stderr)
        evidence={"proof_hash":digest,"elapsed_seconds":result.elapsed_seconds,
                  "returncode":result.returncode,"timed_out":result.timed_out,
                  "lean_version":self.environment.get("lean_version"),
                  "mathlib_revision":self.environment.get("mathlib_revision"),
                  "image":self.environment.get("lean_image"),
                  "image_digest":self.environment.get("production_image_digest"),
                  "lake_manifest_sha256":self.environment.get("lake_manifest_sha256"),
                  "environment_hash":self.environment.get("environment_hash"),
                  "stdout":result.stdout[-12000:],"stderr":result.stderr[-12000:]}
        if result.ok and not any(d.severity=="error" for d in diagnostics):
            return VerificationResult(VerificationStatus.KERNEL_VERIFIED,"lean","Lean kernel accepted artifact",evidence)
        message="; ".join(d.message for d in diagnostics) or result.stderr or "Lean verification failed"
        return VerificationResult(VerificationStatus.FAILED,"lean",message,evidence)
