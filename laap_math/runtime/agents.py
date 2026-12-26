from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

from .models import ResearchEvent


@dataclass(frozen=True)
class AgentPresence:
    agent_id: str
    role: str
    stage: str
    status: str
    subject_id: str | None
    last_event_at: str | None
    trace_id: str | None


AGENT_ROLES = (
    ("discovery-agent", "Discovery Agent", "discovery"),
    ("formal-agent", "Formal Verification", "formal"),
    ("algorithm-agent", "Algorithm Lab", "technology"),
    ("experiment-agent", "Experiment Worker", "experiment"),
    ("evidence-agent", "Evidence Engine", "evidence"),
    ("rsi-agent", "RSI Controller", "rsi"),
)


def project_agent_presence(events: Iterable[ResearchEvent]) -> tuple[AgentPresence, ...]:
    latest: dict[str, ResearchEvent] = {}
    for event in events:
        stage = event.stage.value
        for agent_id, _, agent_stage in AGENT_ROLES:
            if stage == agent_stage:
                current = latest.get(agent_id)
                if current is None or event.occurred_at > current.occurred_at:
                    latest[agent_id] = event
    result = []
    for agent_id, role, stage in AGENT_ROLES:
        event = latest.get(agent_id)
        if event is None:
            result.append(AgentPresence(agent_id, role, stage, "standby", None, None, None))
            continue
        event_name = event.event_type.lower()
        status = "active"
        if any(token in event_name for token in ("verified", "completed", "accepted", "succeeded")):
            status = "verified"
        elif any(token in event_name for token in ("failed", "rejected", "error")):
            status = "attention"
        result.append(AgentPresence(agent_id, role, stage, status, event.subject_id, event.occurred_at, event.trace_id))
    return tuple(result)
