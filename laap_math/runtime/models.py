from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

class RuntimeStage(str, Enum):
    INGEST = "ingest"
    DISCOVERY = "discovery"
    FORMAL = "formal"
    TECHNOLOGY = "technology"
    EXPERIMENT = "experiment"
    EVIDENCE = "evidence"
    MEMORY = "memory"
    RSI = "rsi"

@dataclass(frozen=True)
class ResearchEvent:
    event_id: str
    event_type: str
    stage: RuntimeStage
    subject_id: str
    payload: dict[str, Any]
    occurred_at: str
    trace_id: str
    parent_event_id: str | None = None

    @classmethod
    def create(cls, event_id: str, event_type: str, stage: RuntimeStage, subject_id: str, payload: dict[str, Any], trace_id: str, parent_event_id: str | None = None):
        return cls(event_id, event_type, stage, subject_id, payload, datetime.now(timezone.utc).isoformat(), trace_id, parent_event_id)

@dataclass(frozen=True)
class RuntimeHealth:
    version: str
    status: str
    components: dict[str, str]
    invariants: dict[str, bool]
