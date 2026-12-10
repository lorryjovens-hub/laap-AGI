"""Bounded research loop: model proposes; tools/verifiers provide evidence."""
from __future__ import annotations
from dataclasses import dataclass
from ..models_gateway.base import ModelRequest
from ..models_gateway.router import ModelRouter
from ..tools.registry import ToolRegistry
from .runtime import ResearchRun, ResearchStep
from .state import RunStatus

@dataclass(frozen=True)
class LoopConfig:
    max_steps:int=8

class ResearchLoop:
    def __init__(self, router:ModelRouter, tools:ToolRegistry, config:LoopConfig|None=None):
        self.router=router; self.tools=tools; self.config=config or LoopConfig()
    async def run(self, run:ResearchRun, context:str="")->ResearchRun:
        if run.status != RunStatus.CREATED: raise ValueError("research loop requires a CREATED run")
        run.status=RunStatus.RUNNING
        for i in range(self.config.max_steps):
            prompt=(f"Research problem: {run.problem_id}\nObjective: {run.objective}\nContext: {context}\n"
                    f"Completed steps: {len(run.steps)}\nPropose the next rigorous research action."
                    )
            response=await self.router.generate(ModelRequest(task="research",prompt=prompt))
            run.steps.append(ResearchStep(i+1,"model_proposal",response.text,{"provider":response.provider,"model":response.model}))
            if "STOP_RESEARCH" in response.text: break
        run.status=RunStatus.SUCCEEDED
        return run
