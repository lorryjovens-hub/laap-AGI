"""V1.9 multi-agent mathematical research orchestration contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol
from uuid import uuid4

class ResearchAgentRole(StrEnum):
    EXPLORER="explorer"; LITERATURE="literature"; PROOF="proof"; COUNTEREXAMPLE="counterexample"; FORMALIZER="formalizer"; CRITIC="critic"; SYNTHESIZER="synthesizer"

class LabTaskState(StrEnum):
    PROPOSED="proposed"; READY="ready"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; BLOCKED="blocked"

@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    run_id: str
    role: ResearchAgentRole
    objective: str
    dependencies: tuple[str,...]=()
    state: LabTaskState=LabTaskState.PROPOSED
    priority: int=0
    payload: dict[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class AgentFinding:
    finding_id: str
    task_id: str
    kind: str
    summary: str
    evidence_ids: tuple[str,...]=()
    confidence: float=0.0
    metadata: dict[str,Any]=field(default_factory=dict)

class ResearchAgentExecutor(Protocol):
    def execute(self, task: ResearchTask) -> AgentFinding: ...

class ResearchLab:
    """Deterministic DAG scheduler; execution remains behind a permissioned adapter."""
    def __init__(self, executor: ResearchAgentExecutor):
        self.executor=executor
        self.tasks: dict[str,ResearchTask]={}
        self.findings: dict[str,AgentFinding]={}
    def add_task(self, run_id, role, objective, dependencies=(), priority=0, payload=None):
        task=ResearchTask(uuid4().hex,run_id,role,objective,tuple(dependencies),LabTaskState.PROPOSED,priority,payload or {})
        self.tasks[task.task_id]=task
        return task
    def ready(self):
        done={tid for tid,t in self.tasks.items() if t.state is LabTaskState.SUCCEEDED}
        return tuple(sorted((t for t in self.tasks.values() if t.state in (LabTaskState.PROPOSED,LabTaskState.READY) and all(d in done for d in t.dependencies)),key=lambda x:(-x.priority,x.task_id)))
    def run_once(self):
        ready=self.ready()
        if not ready: return None
        task=ready[0]
        running=ResearchTask(task.task_id,task.run_id,task.role,task.objective,task.dependencies,LabTaskState.RUNNING,task.priority,task.payload)
        self.tasks[task.task_id]=running
        try:
            finding=self.executor.execute(running)
        except Exception as exc:
            self.tasks[task.task_id]=ResearchTask(task.task_id,task.run_id,task.role,task.objective,task.dependencies,LabTaskState.FAILED,task.priority,{**task.payload,"error":str(exc)})
            return self.tasks[task.task_id]
        self.findings[finding.finding_id]=finding
        self.tasks[task.task_id]=ResearchTask(task.task_id,task.run_id,task.role,task.objective,task.dependencies,LabTaskState.SUCCEEDED,task.priority,task.payload)
        return self.tasks[task.task_id]
    def run(self,max_steps=32):
        out=[]
        for _ in range(max_steps):
            item=self.run_once()
            if item is None: break
            out.append(item)
        return tuple(out)
