from __future__ import annotations
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any
import hashlib, json

@dataclass(frozen=True)
class EvidenceKernelResult:
    accepted: bool
    evidence_id: str
    digest: str
    reasons: tuple[str, ...]
    artifact_verified: bool
    trace_verified: bool
    statistical_verified: bool

class EvidenceKernel:
    """Second-stage evidence verifier. It binds evidence to durable artifacts and traces."""
    def __init__(self, artifacts, events, statistics=None):
        self.artifacts = artifacts
        self.events = events
        self.statistics = statistics

    @staticmethod
    def _digest(evidence: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()

    def verify(self, evidence: dict[str, Any]) -> EvidenceKernelResult:
        evidence_id = str(evidence.get("evidence_id", ""))
        reasons: list[str] = []
        artifact_verified = True
        trace_verified = True
        statistical_verified = True
        artifact_id = evidence.get("artifact_id")
        if artifact_id:
            row = self.artifacts.db.execute(
                "SELECT * FROM mug_research_artifacts WHERE artifact_id=?", (artifact_id,)
            ).fetchone()
            if not row:
                artifact_verified = False
                reasons.append("artifact not found")
            else:
                path = Path(row["storage_uri"])
                if not path.exists():
                    artifact_verified = False
                    reasons.append("artifact storage object missing")
                else:
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    if digest != row["content_sha256"]:
                        artifact_verified = False
                        reasons.append("artifact digest mismatch")
        trace_id = evidence.get("trace_id")
        if trace_id:
            trace = self.events.verify_trace(str(trace_id))
            trace_verified = bool(trace.get("verified")) and int(trace.get("events", 0)) > 0
            if not trace_verified:
                reasons.append("trace hash chain is not verified")
        seed_scores = evidence.get("seed_scores")
        baseline_scores = evidence.get("baseline_scores")
        if baseline_scores is not None or seed_scores is not None:
            values = list(baseline_scores or []) + list(seed_scores or [])
            if not values or not all(isfinite(float(x)) for x in values):
                statistical_verified = False
                reasons.append("benchmark scores are not finite or complete")
        digest = self._digest(evidence)
        accepted = bool(evidence_id) and not reasons
        return EvidenceKernelResult(accepted, evidence_id, digest, tuple(reasons),
                                     artifact_verified, trace_verified, statistical_verified)
