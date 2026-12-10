"""Domain events and durable-outbox contracts.

The core is transport agnostic. PostgreSQL/NATS/Kafka adapters can implement the
same contracts without leaking infrastructure concerns into domain models.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
import json
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class EventType(StrEnum):
    ENTITY_CREATED = "entity.created"
    EVIDENCE_ATTACHED = "evidence.attached"
    VERIFICATION_COMPLETED = "verification.completed"
    RESEARCH_STARTED = "research.started"
    RESEARCH_STEP = "research.step"
    RESEARCH_FAILED = "research.failed"
    DISCOVERY_PROPOSED = "discovery.proposed"
    CONTRIBUTION_SUBMITTED = "arena.contribution_submitted"
    CONTRIBUTION_VERIFIED = "arena.contribution_verified"
    MUG_REVISION_CREATED = "mug.revision_created"
    EXPERIMENT_STARTED = "experiment.started"
    EXPERIMENT_COMPLETED = "experiment.completed"
    EXPERIMENT_FAILED = "experiment.failed"
    FAILURE_RECORDED = "research.failure_recorded"
    RESEARCH_JOB_CREATED = "research.job_created"
    RESEARCH_JOB_QUEUED = "research.job_queued"
    RESEARCH_JOB_STARTED = "research.job_started"
    RESEARCH_JOB_COMPLETED = "research.job_completed"
    RESEARCH_JOB_FAILED = "research.job_failed"
    RESEARCH_JOB_BLOCKED = "research.job_blocked"


@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: EventType
    aggregate_id: str
    payload: dict[str, Any]
    sequence: int
    occurred_at: str = field(default_factory=_now)
    correlation_id: str | None = None
    causation_id: str | None = None

    @property
    def digest(self) -> str:
        body = {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "aggregate_id": self.aggregate_id,
            "payload": self.payload,
            "sequence": self.sequence,
            "occurred_at": self.occurred_at,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
        }
        return sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


@dataclass(frozen=True)
class OutboxRecord:
    event: DomainEvent
    status: str = "pending"
    attempts: int = 0
    published_at: str | None = None
    last_error: str | None = None


@dataclass(frozen=True)
class EventEnvelope:
    event: DomainEvent
    event_digest: str
