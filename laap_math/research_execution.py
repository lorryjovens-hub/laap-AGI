"""Research execution services and the V3.6 bounded autonomous execution plane."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Awaitable, Callable
from .evidence_kernel import Evidence
from .failure_graph import FailureKind
from .research_feedback import ResearchFeedbackService, ResearchResult
from .research_queue import ResearchQueue, QueueState
from .research_scheduler import ResearchJob

@dataclass(frozen=True)
class ExecutionOutput:
    summary: str
    evidence: tuple[Evidence,...] = ()

@dataclass(frozen=True)
class ExecutionResult:
    job_id: str
    state: QueueState
    attempts: int
    research_result: ResearchResult

class AutonomousResearchExecutionPlane:
    """Bounded queue-backed execution loop; verification remains evidence-gated."""
    def __init__(self, *, queue: ResearchQueue, jobs: dict[str, ResearchJob],
                 executor: Callable[[ResearchJob], Awaitable[ExecutionOutput]],
                 feedback: ResearchFeedbackService | None = None,
                 worker_id: str = "autonomous-research"):
        self.queue=queue
        self.jobs=jobs
        self.executor=executor
        self.feedback=feedback or ResearchFeedbackService()

    async def run_once(self, worker_id: str | None = None) -> ExecutionResult | None:
        item=self.queue.claim(worker_id or "autonomous-research")
        if item is None:
            return None
        job=self.jobs.get(item.job_id)
        if job is None:
            error=ValueError(f"research job not found: {item.job_id}")
            self.queue.fail(item.job_id,str(error))
            raise error
        try:
            output=await self.executor(job)
            result=self.feedback.record_success(job,summary=output.summary,evidence=output.evidence)
            self.queue.ack(item.job_id)
            return ExecutionResult(item.job_id,QueueState.SUCCEEDED,item.attempts,result)
        except Exception as exc:
            result=self.feedback.record_failure(job,kind=FailureKind.PROOF_FAILURE,message=str(exc),recoverable=item.attempts<item.max_attempts)
            self.queue.fail(item.job_id,str(exc),retry_delay_seconds=0)
            return ExecutionResult(item.job_id,QueueState.QUEUED if item.attempts<item.max_attempts else QueueState.FAILED,item.attempts,result)
