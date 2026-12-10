"""V2.1 durable queue bridge for asynchronous mathematical agent execution."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from ..research_queue import QueueItem, ResearchQueue
from ..research_lab import ResearchTask
from .runtime_v21 import ResearchAgentRuntime

@dataclass(frozen=True)
class AgentJobPayload:
    task: ResearchTask
    context: str = ""

class ResearchAgentJobRunner:
    def __init__(self, queue: ResearchQueue, runtime: ResearchAgentRuntime, worker_id: str, lease_seconds: int = 300):
        if not worker_id.strip(): raise ValueError("worker_id must not be empty")
        if lease_seconds < 1: raise ValueError("lease_seconds must be positive")
        self.queue=queue; self.runtime=runtime; self.worker_id=worker_id; self.lease_seconds=lease_seconds
        self.payloads: dict[str,AgentJobPayload]={}; self.findings: dict[str,Any]={}

    def enqueue_task(self, task: ResearchTask, context: str = "", max_attempts: int = 3):
        if max_attempts < 1: raise ValueError("max_attempts must be positive")
        if task.task_id in self.payloads: return task.task_id
        self.payloads[task.task_id]=AgentJobPayload(task,context)
        self.queue.enqueue(QueueItem(task.task_id,datetime.now(timezone.utc),max_attempts=max_attempts,idempotency_key=f"task:{task.task_id}"))
        return task.task_id

    async def run_once(self):
        item=self.queue.claim(self.worker_id,self.lease_seconds)
        if item is None: return None
        payload=self.payloads.get(item.job_id)
        if payload is None:
            self.queue.fail(item.job_id,"missing task payload")
            return None
        try:
            finding=await self.runtime.execute(payload.task,payload.context)
            self.findings[finding.finding_id]=finding
            self.queue.ack(item.job_id)
            return finding
        except Exception as exc:
            self.queue.fail(item.job_id,str(exc),min(300,2**max(0,item.attempts-1)))
            return None
