"""V3.1 research result feedback loop.

This service is the bridge from execution outcomes back into the mathematical
research loop. It never turns model output into truth; verification is explicit.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from .events import EventService, EventType
from .evidence_kernel import Evidence, EvidenceKind, EvidenceTrust
from .failure_graph import FailureGraph, FailureRecord, FailureKind
from .research_scheduler import ResearchJob, ResearchJobStatus

class ResearchResultKind(StrEnum):
    EVIDENCE="evidence"
    COUNTEREXAMPLE="counterexample"
    FAILURE="failure"
    VERIFIED="verified"

@dataclass(frozen=True)
class ResearchResult:
    job_id: str
    objective_id: str
    candidate_id: str
    kind: ResearchResultKind
    evidence: tuple[Evidence,...]=()
    failure: FailureRecord|None=None
    summary: str=""
    verified: bool=False

class ResearchFeedbackService:
    def __init__(self, *, failure_graph: FailureGraph|None=None, events: EventService|None=None):
        self.failure_graph=failure_graph or FailureGraph()
        self.events=events

    def record_success(self, job: ResearchJob, *, summary: str, evidence: tuple[Evidence,...]) -> ResearchResult:
        if not evidence:
            raise ValueError("successful research requires evidence")
        verified=any(e.trust is EvidenceTrust.VERIFIED and e.verified for e in evidence)
        result=ResearchResult(job.job_id,job.objective_id,job.candidate_id,
                              ResearchResultKind.VERIFIED if verified else ResearchResultKind.EVIDENCE,
                              evidence=evidence,summary=summary,verified=verified)
        if self.events:
            self.events.emit(EventType.RESEARCH_JOB_COMPLETED,job.job_id,
                             {"objective_id":job.objective_id,"candidate_id":job.candidate_id,
                              "verified":verified,"evidence_ids":[e.evidence_id for e in evidence]},job.attempt+1)
        return result

    def record_counterexample(self, job: ResearchJob, *, summary: str, evidence: tuple[Evidence,...]) -> ResearchResult:
        if not evidence or not any(e.kind is EvidenceKind.COUNTEREXAMPLE for e in evidence):
            raise ValueError("counterexample result requires counterexample evidence")
        return ResearchResult(job.job_id,job.objective_id,job.candidate_id,
                              ResearchResultKind.COUNTEREXAMPLE,evidence=evidence,summary=summary)

    def record_failure(self, job: ResearchJob, *, kind: FailureKind, message: str,
                       evidence_ids: tuple[str,...]=(), recoverable: bool=True) -> ResearchResult:
        failure=FailureRecord.create(kind,job.objective_id,message,run_id=job.job_id,
                                     evidence_ids=evidence_ids,recoverable=recoverable,
                                     metadata={"candidate_id":job.candidate_id,"job_id":job.job_id})
        failure=self.failure_graph.add(failure)
        if self.events:
            self.events.emit(EventType.FAILURE_RECORDED,job.job_id,
                             {"failure_id":failure.failure_id,"kind":kind.value,
                              "fingerprint":failure.fingerprint},job.attempt+1)
            self.events.emit(EventType.RESEARCH_JOB_FAILED,job.job_id,
                             {"objective_id":job.objective_id,"failure_id":failure.failure_id,
                              "recoverable":recoverable},job.attempt+2)
        return ResearchResult(job.job_id,job.objective_id,job.candidate_id,
                              ResearchResultKind.FAILURE,failure=failure,summary=message)
