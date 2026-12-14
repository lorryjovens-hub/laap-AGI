from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Any
import hashlib, json

class GateDecision(str,Enum):
    ACCEPT="accept"; REJECT="reject"; HOLD="hold"

@dataclass(frozen=True)
class EvidenceGateResult:
    decision:GateDecision
    evidence_id:str
    digest:str
    reasons:tuple[str,...]
    reproducible:bool
    verified:bool

class EvidenceVerificationGate:
    """Deterministic evidence gate: incomplete or unverifiable results never become capability memory."""
    def evaluate(self,evidence:dict[str,Any])->EvidenceGateResult:
        evidence_id=str(evidence.get("evidence_id",""))
        canonical=json.dumps(evidence,sort_keys=True,separators=(",",":"),default=str)
        digest=hashlib.sha256(canonical.encode()).hexdigest()
        reasons=[]
        if not evidence_id: reasons.append("missing evidence_id")
        sandbox=evidence.get("sandbox") or {}
        if sandbox.get("network_enabled") is True: reasons.append("network execution is forbidden")
        if sandbox.get("production_mutation") is True: reasons.append("production mutation is forbidden")
        status=str(evidence.get("status","")).lower()\n        if str(evidence.get("verification_mode","")).lower() == "reference": reasons.append("reference execution cannot produce scientific evidence")
        verified=status in {"kernel_verified","verified","succeeded"}
        reproducible=bool(evidence.get("proof_hash") or evidence.get("seed_scores") or evidence.get("environment_hash") or evidence.get("environment"))
        if not reproducible: reasons.append("missing reproducibility anchor")
        if status in {"failed","rejected"}: reasons.append("worker reported failure")
        if reasons: decision=GateDecision.REJECT
        elif verified: decision=GateDecision.ACCEPT
        else: decision=GateDecision.HOLD
        return EvidenceGateResult(decision,evidence_id,digest,tuple(reasons),reproducible,verified)
