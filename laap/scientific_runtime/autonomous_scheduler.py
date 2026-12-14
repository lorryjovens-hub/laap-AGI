from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class DispatchResult:
    job_id: str | None
    status: str
    worker_id: str
    result: dict[str, Any] | None = None

class AutonomousScientificScheduler:
    """Durable dispatcher: queued Research Jobs -> the existing unified execution path."""
    def __init__(self, store):
        self.store = store

    def dispatch_once(self, worker_id: str = "scientific-auto-worker") -> DispatchResult:
        job = self.store.jobs.claim(worker_id)
        if job is None:
            return DispatchResult(None, "idle", worker_id)
        result = self.store.execute_scientific_job(job.job_id, worker_id)
        return DispatchResult(job.job_id, str(result.get("status", "unknown")), worker_id, result)

    def dispatch(self, max_jobs: int = 1, worker_id: str = "scientific-auto-worker") -> list[DispatchResult]:
        if max_jobs < 1 or max_jobs > 100:
            raise ValueError("max_jobs must be between 1 and 100")
        results = []
        for _ in range(max_jobs):
            result = self.dispatch_once(worker_id)
            results.append(result)
            if result.job_id is None:
                break
        return results
