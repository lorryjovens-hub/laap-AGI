from __future__ import annotations
from dataclasses import dataclass, asdict
from math import isfinite
import hashlib, json

@dataclass(frozen=True)
class EvidenceCertificate:
    certificate_id:str
    evidence_id:str
    digest:str
    artifact_digest:str|None
    trace_digest:str|None
    environment_hash:str|None
    seeds:tuple[int,...]
    statistical_test:str|None
    formal_status:str|None
    independent_replication:bool
    accepted:bool
    reasons:tuple[str,...]

class EvidenceKernel2:
    """Typed evidence certificate layer. It never upgrades a hypothesis into fact by itself."""
    def certify(self, evidence:dict)->EvidenceCertificate:
        reasons=[]; eid=str(evidence.get("evidence_id",""))
        artifact_digest=evidence.get("artifact_digest"); trace_digest=evidence.get("trace_digest")
        env=evidence.get("environment_hash"); seeds=tuple(int(x) for x in evidence.get("seeds",()))
        scores=list(evidence.get("baseline_scores",()))+list(evidence.get("candidate_scores",()))
        if not eid: reasons.append("missing evidence_id")
        if not artifact_digest: reasons.append("missing artifact_digest")
        if not trace_digest: reasons.append("missing trace_digest")
        if not env: reasons.append("missing environment_hash")
        if not seeds: reasons.append("missing reproducibility seeds")
        if scores and not all(isfinite(float(x)) for x in scores): reasons.append("non-finite benchmark score")
        if evidence.get("formal_required") and evidence.get("formal_status")!="kernel_verified":
            reasons.append("formal verification is required")
        if evidence.get("replication_required") and not evidence.get("independent_replication"):
            reasons.append("independent replication is required")
        payload={k:evidence[k] for k in sorted(evidence)}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,default=str,separators=(",",":")).encode()).hexdigest()
        return EvidenceCertificate(
            f"cert:{digest[:24]}",eid,digest,artifact_digest,trace_digest,env,seeds,
            evidence.get("statistical_test"),evidence.get("formal_status"),
            bool(evidence.get("independent_replication")),not reasons,tuple(reasons))
