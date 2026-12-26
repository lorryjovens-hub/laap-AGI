"""Event-aware V3.0 scheduler facade.

The facade keeps scheduling decisions deterministic and emits lifecycle events.
It intentionally does not execute mathematical tools; workers remain the execution boundary.
"""
from __future__ import annotations
from .events import EventService, EventType
from .research_scheduler import ResearchExecutionPlan, ResearchJobStatus, ResearchJob
from .research_queue import ResearchQueue

class ResearchSchedulerService:
    def __init__(self, scheduler, events: EventService|None=None, queue: ResearchQueue|None=None):
        self.scheduler=scheduler
        self.events=events
        self.queue=queue or scheduler.queue
    def schedule(self, objective_id, candidate, frontier_score, request):
        plan=self.scheduler.plan(objective_id,candidate,frontier_score,request)
        for i,job in enumerate(plan.jobs):
            if self.events:
                self.events.emit(EventType.RESEARCH_JOB_CREATED,job.job_id,{"objective_id":objective_id,"candidate_id":candidate.candidate_id,"kind":job.kind.value,"model_id":job.model_id},i+1)
        count=self.scheduler.enqueue(plan)
        if self.events:
            for i,job in enumerate(plan.jobs):
                if not job.dependencies:
                    self.events.emit(EventType.RESEARCH_JOB_QUEUED,job.job_id,{"plan_id":plan.plan_id,"priority":job.priority},i+1)
        return plan,count
    def transition(self, job: ResearchJob, status: ResearchJobStatus, sequence:int=1, error:str|None=None):
        if status is ResearchJobStatus.SUCCEEDED: event_type=EventType.RESEARCH_JOB_COMPLETED
        elif status is ResearchJobStatus.FAILED: event_type=EventType.RESEARCH_JOB_FAILED
        elif status is ResearchJobStatus.BLOCKED: event_type=EventType.RESEARCH_JOB_BLOCKED
        elif status is ResearchJobStatus.RUNNING: event_type=EventType.RESEARCH_JOB_STARTED
        else: return
        if self.events:
            self.events.emit(event_type,job.job_id,{"status":status.value,"attempt":job.attempt,"error":error},sequence)
