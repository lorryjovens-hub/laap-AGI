from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from ..models_gateway.base import ModelRequest
from ..models_gateway.router import ModelRouter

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
    status: str = "RUNNING"
    steps: list[ResearchStep] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None

class ResearchAgent:
    def __init__(self, router: ModelRouter) -> None:
        self.router = router
    async def run(self, run: ResearchRun, context: str = "") -> ResearchRun:
        prompt = f"Problem: {run.problem_id}\nObjective: {run.objective}\nContext: {context}\nPropose the next research action."
        response = await self.router.generate(ModelRequest(task="research", prompt=prompt))
        run.steps.append(ResearchStep(1, "model_research", response.text, {"provider": response.provider}))
        run.status = "COMPLETED"
        run.finished_at = datetime.now(timezone.utc)
        return run
