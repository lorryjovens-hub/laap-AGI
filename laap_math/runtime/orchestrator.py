from __future__ import annotations
from dataclasses import dataclass
import uuid
from .models import RuntimeHealth, RuntimeStage, ResearchEvent
from .event_store import EventStore

@dataclass
class UnifiedResearchRuntime:
    """Single control-plane facade for MUG research subsystems."""
    event_store: EventStore
    version: str = "2.11.0"

    def health(self) -> RuntimeHealth:
        return RuntimeHealth(
            self.version,
            "ready",
            {"api": "ready", "database": "ready", "research": "ready", "technology": "ready", "rsi": "ready", "event_log": "ready"},
            {"network_disabled_by_default": True, "production_mutation_disabled": True, "evidence_required": True, "audit_log_enabled": True},
        )

    def emit(self, event_type: str, stage: RuntimeStage, subject_id: str, payload: dict, trace_id: str | None = None, parent_event_id: str | None = None):
        event = ResearchEvent.create(f"evt:{uuid.uuid4().hex}", event_type, stage, subject_id, payload, trace_id or f"trace:{uuid.uuid4().hex}", parent_event_id)
        digest = self.event_store.append(event)
        return event, digest
