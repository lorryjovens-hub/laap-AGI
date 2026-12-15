from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable
import uuid

from .jobs import ResearchJobQueue
from .models import RuntimeStage
from .policy import SandboxPolicy
from .worker import LocalWorkerExecutor, WorkerCapability, WorkerKind
from .domain_workers import DomainWorkerRegistry
from .evidence_gate import EvidenceVerificationGate, GateDecision


@dataclass(frozen=True)
class ActionResult:
    job_id: str
    action: str
    status: str
    evidence: dict[str, Any]


class ResearchActionOrchestrator:
    ALLOWED = frozenset({"explore", "prove", "research", "benchmark", "verify"})

    def __init__(
        self,
        jobs: ResearchJobQueue,
        emit: Callable[..., Any],
        domain_workers=None,
        record_gate: Callable[..., Any] | None = None,
    ):
        self.jobs = jobs
        self.emit = emit
        self.domain_workers = domain_workers or DomainWorkerRegistry()
        self.evidence_gate = EvidenceVerificationGate()
        self.record_gate = record_gate

    def execute_next(self, worker_id="local-research-worker"):
        job = self.jobs.claim(worker_id)
        return self.execute_job(job.job_id, worker_id) if job else None

    def execute_job(self, job_id: str, worker_id="local-research-worker"):
        job = self.jobs.claim(worker_id, job_id=job_id)
        if job is None:
            return None
        if job.status.value != "running":
            return ActionResult(
                job.job_id,
                str(job.payload.get("action", "")),
                job.status.value,
                {"error": "job could not be claimed"},
            )
        action = str(job.payload.get("action", "")).lower()
        trace_id = str(job.payload.get("trace_id") or f"trace:{uuid.uuid4().hex}")
        try:
            if action not in self.ALLOWED:
                raise ValueError(f"unsupported research action: {action}")
            SandboxPolicy().validate()
            evidence = LocalWorkerExecutor(self._dispatch).execute(
                job.job_id,
                job.payload,
                WorkerCapability(worker_id=worker_id, kind=WorkerKind.CPU, network_enabled=False),
            )
            return self._gate_and_finalize(job.job_id, action, evidence, trace_id)

        except Exception as exc:
            failed = self.jobs.fail(job.job_id, str(exc))
            self.emit(
                "research.action.failed", RuntimeStage.EVIDENCE, job.job_id,
                {"action": action, "error": str(exc), "status": failed.status.value}, trace_id,
            )
            return ActionResult(job.job_id, action, failed.status.value, {"error": str(exc)})

    async def execute_next_domain(self, worker_id="local-research-worker"):
        job = self.jobs.claim(worker_id)
        return await self.execute_domain_job(job.job_id, worker_id) if job else None

    async def execute_domain_job(self, job_id: str, worker_id="local-research-worker"):
        job = self.jobs.claim(worker_id, job_id=job_id)
        if job is None:
            return None
        if job.status.value != "running":
            return ActionResult(
                job.job_id,
                str(job.payload.get("action", "")),
                job.status.value,
                {"error": "job could not be claimed"},
            )

        action = str(job.payload.get("action", "")).lower()
        trace_id = str(job.payload.get("trace_id") or f"trace:{uuid.uuid4().hex}")
        try:
            if action not in self.ALLOWED:
                raise ValueError(f"unsupported research action: {action}")
            SandboxPolicy().validate()
            evidence = await self.domain_workers.execute(
                action, job.job_id, job.payload, worker_id
            )
            return self._gate_and_finalize(job.job_id, action, evidence, trace_id)
        except Exception as exc:
            failed = self.jobs.fail(job.job_id, str(exc))
            self.emit(
                "research.domain.failed", RuntimeStage.EVIDENCE, job.job_id,
                {"action": action, "error": str(exc), "status": failed.status.value}, trace_id,
            )
            return ActionResult(job.job_id, action, failed.status.value, {"error": str(exc)})

    def _gate_and_finalize(self, job_id: str, action: str, evidence: dict[str, Any], trace_id: str):
        gate = self.evidence_gate.evaluate(evidence)
        enriched = {
            **evidence,
            "gate_decision": gate.decision.value,
            "evidence_digest": gate.digest,
            "gate_reasons": list(gate.reasons),
            "trace_id": trace_id,
        }
        if self.record_gate:
            self.record_gate(
                evidence_id=str(evidence.get("evidence_id", f"job:{job_id}")),
                job_id=job_id,
                decision=gate.decision.value,
                evidence_digest=gate.digest,
                reasons=gate.reasons,
                trace_id=trace_id,
            )
        if gate.decision == GateDecision.ACCEPT:
            self.jobs.complete(job_id, enriched)
            status = "accepted"
            event_type = "research.evidence.accepted"
        else:
            self.jobs.fail(job_id, "evidence gate rejected: " + "; ".join(gate.reasons))
            status = "rejected"
            event_type = "research.evidence.rejected"

        self.emit(
            event_type, RuntimeStage.EVIDENCE, job_id,
            {"action": action, "decision": gate.decision.value, "evidence": enriched}, trace_id,
        )
        return ActionResult(job_id, action, status, enriched)

    @staticmethod
    def _dispatch(job_id, payload, capability):
        return {
            "evidence_id": f"evidence:{uuid.uuid4().hex}",
            "job_id": job_id,
            "node_id": str(payload["node_id"]),
            "action": str(payload["action"]),
            "worker_id": capability.worker_id,
            "sandbox": {"network_enabled": False, "production_mutation": False},
            "status": "pending",
            "result": "queued-for-domain-executor",
        }
