"""Durable research execution primitives for V1.5."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from hashlib import sha256
from typing import Any, Protocol
from uuid import uuid4

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

class ResearchJobStatus(str, Enum):
    QUEUED="queued"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; CANCELLED="cancelled"

@dataclass(frozen=True)
class ResearchSession:
    session_id: str
    subject_id: str
    created_at: str
    expires_at: str | None = None

@dataclass
class ResearchJob:
    job_id: str
    session_id: str
    query: str
    status: ResearchJobStatus = ResearchJobStatus.QUEUED
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    run_id: str | None = None
    error: str | None = None

class ResearchStore(Protocol):
    def save_session(self, session: ResearchSession) -> None: ...
    def save_job(self, job: ResearchJob) -> None: ...
    def get_job(self, job_id: str) -> ResearchJob | None: ...

class MemoryResearchStore:
    def __init__(self): self.sessions={}; self.jobs={}
    def save_session(self, session): self.sessions[session.session_id]=session
    def save_job(self, job): self.jobs[job.job_id]=job
    def get_job(self, job_id): return self.jobs.get(job_id)

class ResearchExecutionService:
    def __init__(self, store: ResearchStore): self.store=store
    def create_session(self, subject_id: str, expires_at: str|None=None):
        if not subject_id.strip(): raise ValueError("subject_id must not be empty")
        s=ResearchSession(uuid4().hex, subject_id, _now(), expires_at); self.store.save_session(s); return s
    def enqueue(self, session_id: str, query: str):
        if not session_id.strip(): raise ValueError("session_id must not be empty")
        if not query.strip(): raise ValueError("query must not be empty")
        j=ResearchJob(uuid4().hex, session_id, query.strip()); self.store.save_job(j); return j

@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    kind: str
    title: str
    content_hash: str
    source_id: str|None=None
    source_revision: str|None=None
    environment_hash: str|None=None
    verified: bool=False

@dataclass(frozen=True)
class EvidenceBundle:
    bundle_id: str
    run_id: str
    created_at: str
    items: tuple[EvidenceItem,...]
    bundle_hash: str
    @staticmethod
    def build(run_id: str, items: list[EvidenceItem]):
        canonical="\n".join(f"{i.evidence_id}|{i.kind}|{i.title}|{i.content_hash}|{i.source_id}|{i.source_revision}|{i.environment_hash}|{i.verified}" for i in sorted(items,key=lambda x:x.evidence_id))
        return EvidenceBundle(uuid4().hex,run_id,_now(),tuple(items),sha256(canonical.encode()).hexdigest())

class EvidenceBundleStore(Protocol):
    def save(self,bundle: EvidenceBundle)->None: ...
    def get(self,bundle_id: str)->EvidenceBundle|None: ...

class MemoryEvidenceBundleStore:
    def __init__(self): self.bundles={}
    def save(self,bundle): self.bundles[bundle.bundle_id]=bundle
    def get(self,bundle_id): return self.bundles.get(bundle_id)

class CitationExporter:
    @staticmethod
    def to_records(bundle: EvidenceBundle)->list[dict[str,Any]]:
        return [i.__dict__ for i in bundle.items]
