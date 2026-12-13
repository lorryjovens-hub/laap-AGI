from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from typing import Awaitable,Callable
from ..evidence_kernel import Evidence,EvidenceKind,EvidenceTrust
from ..verification.models import VerificationStatus
from .models import ProofArtifact

@dataclass(frozen=True)
class VerificationBridgeResult:
    evidence:Evidence|None
    status:str
    message:str
    environment_hash:str|None=None

async def verify_and_attest(artifact:ProofArtifact, verifier:Callable[[str],Awaitable[object]])->VerificationBridgeResult:
    """Only an actual Lean verifier result may produce kernel evidence."""
    result=await verifier(artifact.text)
    status=getattr(result,"status",None)
    status_value=getattr(status,"value",str(status))
    if status_value!="kernel_verified":
        return VerificationBridgeResult(None,status_value,getattr(result,"message","verification failed"))
    ev=getattr(result,"evidence",{}) or {}
    env=ev.get("environment_hash")
    if not env:
        return VerificationBridgeResult(None,status_value,"kernel verification missing environment hash")
    proof_hash=sha256(artifact.text.encode()).hexdigest()
    evidence=Evidence(
        evidence_id="ev_"+proof_hash[:24],subject_id=artifact.artifact_id,
        kind=EvidenceKind.LEAN_KERNEL,trust=EvidenceTrust.VERIFIED,content_hash=proof_hash,
        source_id=artifact.source_id,source_revision=artifact.source_revision,
        environment_hash=env,verifier="lean-kernel",verified=True,
        metadata={"formal_system":"lean","verification_status":status_value})
    return VerificationBridgeResult(evidence,status_value,getattr(result,"message","verified"),env)
