from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import hashlib, json, os

@dataclass(frozen=True)
class DomainEvidence:
    evidence_id:str
    domain:str
    status:str
    payload:dict[str,Any]

class DomainWorkerRegistry:
    """Safe domain adapters. Adapters never receive network or production mutation."""
    def __init__(self, lean_worker=None):
        self.lean_worker=lean_worker

    async def execute(self, action:str, job_id:str, payload:dict, worker_id:str)->dict[str,Any]:
        if action in {"prove","verify"} and payload.get("artifact"):
            if self.lean_worker is None:
                return self._pending(job_id,action,payload,worker_id,"lean_worker_not_configured")
            result=await self.lean_worker.verify(str(payload["artifact"]))
            return {
                "evidence_id":f"evidence:{hashlib.sha256((job_id+str(payload['artifact'])).encode()).hexdigest()}",
                "domain":"lean","status":result.status.value,
                "message":result.message,"evidence":result.evidence,
                "worker_id":worker_id,"sandbox":{"network_enabled":False,"production_mutation":False}
            }
        if action=="benchmark":
            return self._pending(job_id,action,payload,worker_id,"benchmark_spec_required")
        if action=="research":
            return self._pending(job_id,action,payload,worker_id,"research_executor_required")
        return self._pending(job_id,action,payload,worker_id,"exploration_recorded")

    @staticmethod
    def _pending(job_id,action,payload,worker_id,reason):
        return {"evidence_id":f"evidence:{job_id}","domain":"research","status":"pending","reason":reason,
                "worker_id":worker_id,"node_id":str(payload.get("node_id","")),"action":action,
                "sandbox":{"network_enabled":False,"production_mutation":False}}
