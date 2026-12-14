from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import json
from .execution import ExecutionKind, ExecutionRequest, ExecutionArtifact, ScientificExecutionFabric

@dataclass
class WorkerFabricResult:
    execution: ExecutionArtifact
    evidence: dict[str, Any]

class ResearchWorkerFabric:
    """Bridge durable research jobs to typed, sandboxed scientific executors."""
    ACTION_TO_KIND = {
        "prove": ExecutionKind.PROOF,
        "verify": ExecutionKind.PROOF,
        "benchmark": ExecutionKind.BENCHMARK,
        "research": ExecutionKind.SIMULATION,
        "explore": ExecutionKind.EXPERIMENT,
    }

    def __init__(self, jobs, execution_fabric: ScientificExecutionFabric, artifact_store=None):
        self.jobs = jobs
        self.execution_fabric = execution_fabric
        self.artifact_store = artifact_store

    def execute_job(self, job, worker_id: str) -> WorkerFabricResult:
        action = str(job.payload.get("action", "")).lower()
        kind = self.ACTION_TO_KIND.get(action)
        if kind is None:
            raise ValueError(f"unsupported scientific action: {action}")

        request = ExecutionRequest(
            job.job_id,
            kind,
            dict(job.payload),
            int(job.payload.get("max_runtime_seconds", 300)),
            False,
        )
        artifact = self.execution_fabric.execute(request)

        stored_id = None
        if self.artifact_store is not None:
            stored = self.artifact_store.put_bytes(
                json.dumps({"execution_artifact": artifact.__dict__}, sort_keys=True, default=str).encode(),
                {"job_id": job.job_id, "worker_id": worker_id, "execution_kind": kind.value},
            )
            stored_id = stored.artifact_id

        evidence = {
            **dict(artifact.evidence),
            "evidence_id": f"evidence:{artifact.digest}",
            "artifact_digest": artifact.digest,
            "artifact_id": stored_id,
            "job_id": job.job_id,
            "cycle_id": job.payload.get("cycle_id"),
            "hypothesis_id": job.payload.get("hypothesis_id"),
            "node_id": job.payload.get("node_id"),
            "domain": str(job.payload.get("domain", kind.value)),
            "status": artifact.status,
            "verification_mode": str(artifact.evidence.get("verification_mode", "reference")),
            "worker_id": worker_id,
            "sandbox": {"network_enabled": False, "production_mutation": False},
        }
        return WorkerFabricResult(artifact, evidence)
