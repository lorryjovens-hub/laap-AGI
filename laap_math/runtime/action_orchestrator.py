from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable
import uuid
from .jobs import ResearchJobQueue
from .models import RuntimeStage
from .policy import SandboxPolicy
from .worker import LocalWorkerExecutor, WorkerCapability, WorkerKind
from .domain_workers import DomainWorkerRegistry

@dataclass(frozen=True)
class ActionResult:
    job_id: str
    action: str
    status: str
    evidence: dict[str, Any]

class ResearchActionOrchestrator:
    ALLOWED=frozenset({"explore","prove","research","benchmark","verify"})
    def __init__(self,jobs:ResearchJobQueue,emit:Callable[...,Any],domain_workers=None):
        self.jobs=jobs; self.emit=emit; self.domain_workers=domain_workers or DomainWorkerRegistry()
    def execute_next(self,worker_id="local-research-worker"):
        job=self.jobs.claim(worker_id)
        if job is None: return None
        action=str(job.payload.get("action","")).lower()
        trace_id=str(job.payload.get("trace_id") or f"trace:{uuid.uuid4().hex}")
        try:
            if action not in self.ALLOWED: raise ValueError(f"unsupported research action: {action}")
            policy=SandboxPolicy(); policy.validate()
            capability=WorkerCapability(worker_id=worker_id,kind=WorkerKind.CPU,network_enabled=False)
            evidence=LocalWorkerExecutor(self._dispatch).execute(job.job_id,job.payload,capability)
            self.jobs.complete(job.job_id,evidence)
            self.emit("research.action.completed",RuntimeStage.EVIDENCE,job.job_id,{"action":action,"evidence":evidence},trace_id)
            return ActionResult(job.job_id,action,"succeeded",evidence)
        except Exception as exc:
            failed=self.jobs.fail(job.job_id,str(exc))
            self.emit("research.action.failed",RuntimeStage.EVIDENCE,job.job_id,{"action":action,"error":str(exc),"status":failed.status.value},trace_id)
            return ActionResult(job.job_id,action,failed.status.value,{"error":str(exc)})
    async def execute_next_domain(self, worker_id="local-research-worker"):
        job=self.jobs.claim(worker_id)
        if job is None: return None
        action=str(job.payload.get("action","")).lower()
        trace_id=str(job.payload.get("trace_id") or "trace:"+uuid.uuid4().hex)
        try:
            if action not in self.ALLOWED: raise ValueError("unsupported research action: "+action)
            policy=SandboxPolicy(); policy.validate()
            evidence=await self.domain_workers.execute(action,job.job_id,job.payload,worker_id)
            if evidence.get("status") == "failed": self.jobs.fail(job.job_id,evidence.get("message","domain verification failed"))
            else: self.jobs.complete(job.job_id,evidence)
            self.emit("research.domain.completed",RuntimeStage.EVIDENCE,job.job_id,{"action":action,"evidence":evidence},trace_id)
            return ActionResult(job.job_id,action,evidence.get("status","succeeded"),evidence)
        except Exception as exc:
            failed=self.jobs.fail(job.job_id,str(exc))
            self.emit("research.domain.failed",RuntimeStage.EVIDENCE,job.job_id,{"action":action,"error":str(exc),"status":failed.status.value},trace_id)
            return ActionResult(job.job_id,action,failed.status.value,{"error":str(exc)})
    @staticmethod
    def _dispatch(job_id,payload,capability):
        return {"evidence_id":f"evidence:{uuid.uuid4().hex}","job_id":job_id,"node_id":str(payload["node_id"]),"action":str(payload["action"]),"worker_id":capability.worker_id,"sandbox":{"network_enabled":False,"production_mutation":False},"result":"queued-for-domain-executor"}
