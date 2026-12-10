"""Bounded, auditable research loop with structured action execution."""
from __future__ import annotations
from dataclasses import dataclass
from ..models_gateway.base import ModelRequest
from ..models_gateway.router import ModelRouter
from ..tools.base import ToolContext
from ..tools.registry import ToolRegistry
from ..actions import ActionPlanner, ActionKind
from .runtime import ResearchRun, ResearchStep
from .state import RunStatus

@dataclass(frozen=True)
class LoopConfig:
    max_steps:int=8
    permissions:frozenset[str]=frozenset()

class ResearchLoop:
    def __init__(self,router:ModelRouter,tools:ToolRegistry,config:LoopConfig|None=None):
        self.router=router; self.tools=tools; self.config=config or LoopConfig(); self.planner=ActionPlanner()

    async def run(self,run:ResearchRun,context:str="")->ResearchRun:
        if run.status != RunStatus.CREATED: raise ValueError("research loop requires a CREATED run")
        run.status=RunStatus.RUNNING
        for i in range(self.config.max_steps):
            prompt=(f"Problem: {run.problem_id}\nObjective: {run.objective}\nContext: {context}\n"
                    "Return exactly one JSON object with action, arguments, rationale and action_id. "
                    f"Allowed actions: {', '.join(k.value for k in ActionKind)}.")
            response=await self.router.generate(ModelRequest(task="research",prompt=prompt))
            action=self.planner.parse(response.text)
            metadata={"provider":response.provider,"model":response.model,"kind":action.kind.value}
            if action.kind==ActionKind.CALCULATE:
                result=await self.tools.execute("arithmetic",action.arguments,ToolContext(run.run_id,self.config.permissions))
                run.steps.append(ResearchStep(i+1,action.kind.value,str(result.output if result.ok else result.error),{**metadata,"ok":result.ok,"evidence":result.metadata}))
            elif action.kind==ActionKind.QUERY_GRAPH:
                result=await self.tools.execute("graph_lookup",action.arguments,ToolContext(run.run_id,self.config.permissions))
                run.steps.append(ResearchStep(i+1,action.kind.value,str(result.output if result.ok else result.error),{**metadata,"ok":result.ok,"evidence":result.metadata}))
            else:
                run.steps.append(ResearchStep(i+1,action.kind.value,response.text,metadata))
            if action.kind==ActionKind.STOP: break
        run.status=RunStatus.SUCCEEDED
        return run
