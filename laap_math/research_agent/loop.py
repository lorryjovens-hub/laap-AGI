"""Bounded research loop with structured actions, trusted tools and durable checkpoints."""
from __future__ import annotations
from dataclasses import dataclass
from ..models_gateway.base import ModelRequest
from ..models_gateway.router import ModelRouter
from ..tools.base import ToolContext
from ..tools.registry import ToolRegistry
from ..actions import ActionPlanner, ActionKind
from ..research_memory.models import MemoryKind, ResearchMemoryItem
from ..research_memory.store import ResearchMemoryStore
from .runtime import ResearchRun, ResearchStep
from .state import RunStatus
from .checkpoints import CheckpointStore

@dataclass(frozen=True)
class LoopConfig:
    max_steps:int=8
    permissions:frozenset[str]=frozenset()
    checkpoint_every_step:bool=True

class ResearchLoop:
    def __init__(self,router:ModelRouter,tools:ToolRegistry,config:LoopConfig|None=None,
                 checkpoints:CheckpointStore|None=None,memory:ResearchMemoryStore|None=None):
        self.router=router; self.tools=tools; self.config=config or LoopConfig()
        self.planner=ActionPlanner(); self.checkpoints=checkpoints; self.memory=memory

    async def run(self,run:ResearchRun,context:str="")->ResearchRun:
        if run.status != RunStatus.CREATED: raise ValueError("research loop requires a CREATED run")
        run.status=RunStatus.RUNNING
        if self.checkpoints: self.checkpoints.save(run)
        try:
            for i in range(self.config.max_steps):
                prompt=(f"Problem: {run.problem_id}\nObjective: {run.objective}\nContext: {context}\n"
                        "Return exactly one JSON object with action, arguments, rationale and action_id. "
                        f"Allowed actions: {', '.join(k.value for k in ActionKind)}.")
                response=await self.router.generate(ModelRequest(task="research",prompt=prompt))
                action=self.planner.parse(response.text)
                metadata={"provider":response.provider,"model":response.model,"kind":action.kind.value,
                          "action_id":action.action_id,"rationale":action.rationale}
                output=response.text; evidence={}; ok=True; error=None
                tool_name=None
                if action.kind==ActionKind.CALCULATE: tool_name="arithmetic"
                elif action.kind==ActionKind.QUERY_GRAPH: tool_name="graph_lookup"
                elif action.kind in {ActionKind.VERIFY,ActionKind.FORMALIZE_LEAN}: tool_name="lean_verify" if action.kind==ActionKind.VERIFY else None
                if tool_name:
                    result=await self.tools.execute(tool_name,action.arguments,ToolContext(run.run_id,self.config.permissions))
                    ok=result.ok; output=result.output; error=result.error; evidence=result.metadata
                    metadata["tool"]=tool_name; metadata["evidence"]=evidence
                step=ResearchStep(i+1,action.kind.value,str(output if error is None else error),{**metadata,"ok":ok})
                run.steps.append(step)
                if self.memory:
                    kind=MemoryKind.FAILURE if not ok else (MemoryKind.EVIDENCE if evidence else MemoryKind.DECISION)
                    self.memory.put(ResearchMemoryItem(
                        id=f"{run.run_id}:step:{step.index}",run_id=run.run_id,kind=kind,
                        content=step.output,confidence=1.0 if kind==MemoryKind.EVIDENCE else 0.5,
                        metadata=step.metadata))
                if self.checkpoints and self.config.checkpoint_every_step: self.checkpoints.save(run)
                if action.kind==ActionKind.STOP: break
            run.status=RunStatus.SUCCEEDED
        except Exception:
            run.status=RunStatus.FAILED
            if self.checkpoints: self.checkpoints.save(run)
            raise
        if self.checkpoints: self.checkpoints.save(run)
        return run
