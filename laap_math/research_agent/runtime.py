from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from ..models_gateway.base import ModelRequest
from ..models_gateway.router import ModelRouter
from .events import ResearchEvent, ResearchEventStore
from .state import RunStatus, transition

@dataclass
class ResearchStep:
    index: int
    action: str
    output: str
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass
class ResearchRun:
    run_id: str
    problem_id: str
    objective: str
    status: RunStatus = RunStatus.CREATED
    steps: list[ResearchStep] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None

class ResearchAgent:
    """Minimal durable-aware research orchestrator.

    The model proposes actions; trusted tools and verifiers determine evidence.
    """
    def __init__(self, router: ModelRouter, event_store: ResearchEventStore | None = None) -> None:
        self.router = router
        self.events = event_store

    def _emit(self, run: ResearchRun, event_type: str, payload: dict[str, Any]) -> None:
        if not self.events: return
        seq=len(self.events.list(run.run_id))+1
        self.events.append(ResearchEvent(run.run_id, seq, event_type, payload))

    async def run(self, run: ResearchRun, context: str = "") -> ResearchRun:
        run.status=transition(run.status, RunStatus.RUNNING)
        self._emit(run, "RUN_STARTED", {"problem_id":run.problem_id,"objective":run.objective})
        try:
            prompt=(f"Problem: {run.problem_id}\\nObjective: {run.objective}\\nContext: {context}\\n"
                    "Propose the next research action. Clearly separate hypotheses from verified facts.")
            response=await self.router.generate(ModelRequest(task="research", prompt=prompt))
            step=ResearchStep(len(run.steps)+1,"model_research",response.text,{"provider":response.provider,"model":response.model})
            run.steps.append(step)
            self._emit(run,"MODEL_PROPOSAL",{"step":step.index,"provider":response.provider,"model":response.model})
            run.status=transition(run.status,RunStatus.SUCCEEDED)
            run.finished_at=datetime.now(timezone.utc)
            self._emit(run,"RUN_SUCCEEDED",{"steps":len(run.steps)})
            return run
        except Exception as exc:
            run.status=transition(run.status,RunStatus.FAILED)
            run.finished_at=datetime.now(timezone.utc)
            self._emit(run,"RUN_FAILED",{"error":type(exc).__name__})
            raise
