"""V1.9 multi-agent mathematical research orchestration contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol
from uuid import uuid4

class ResearchAgentRole(StrEnum):
    EXPLORER="explorer"; LITERATURE="literature"; PROOF="proof"; COUNTEREXAMPLE="counterexample"; FORMALIZER="formalizer"; CRITIC="critic"; SYNTHESIZER="synthesizer"

class LabTaskState(StrEnum):
    PROPOSED="proposed"; READY="ready"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; BLOCKED="blocked"; CANCELLED="cancelled"

@dataclass(frozen=True)
class ResearchTask:
    task_id: str; run_id: str; role: ResearchAgentRole; objective: str
    dependencies: tuple[str,...]=(); state: LabTaskState=LabTaskState.PROPOSED
    priority: int=0; payload: dict[str,Any]=field(default_factory=dict); attempt: int=0

@dataclass(frozen=True)
class AgentFinding:
    finding_id: str; task_id: str; kind: str; summary: str
    evidence_ids: tuple[str,...]=(); confidence: float=0.0; metadata: dict[str,Any]=field(default_factory=dict)

class ResearchAgentExecutor(Protocol):
    def execute(self, task: ResearchTask) -> AgentFinding: ...

class ResearchLab:
    """Bounded deterministic DAG scheduler; durable execution is supplied by an adapter."""
    def __init__(self, executor: ResearchAgentExecutor):
        self.executor=executor; self.tasks={}; self.findings={}; self.transitions=[]
    def add_task(self, run_id, role, objective, dependencies=(), priority=0, payload=None, task_id=None):
        tid=task_id or uuid4().hex
        if tid in self.tasks: raise ValueError(f"task already exists: {tid}")
        task=ResearchTask(tid,run_id,role,objective,tuple(dependencies),LabTaskState.PROPOSED,priority,payload or {},0)
        self.tasks[tid]=task; self.transitions.append((tid,LabTaskState.PROPOSED.value)); return task
    def _set(self, task, state, **changes):
        updated=ResearchTask(task.task_id,task.run_id,task.role,task.objective,task.dependencies,state,task.priority,{**task.payload,**changes.get("payload",{})},changes.get("attempt",task.attempt))
        self.tasks[task.task_id]=updated; self.transitions.append((task.task_id,state.value)); return updated
    def ready(self):
        done={tid for tid,t in self.tasks.items() if t.state is LabTaskState.SUCCEEDED}
        blocked={tid for tid,t in self.tasks.items() if t.state is LabTaskState.BLOCKED}
        return tuple(sorted((t for t in self.tasks.values() if t.state in (LabTaskState.PROPOSED,LabTaskState.READY) and not any(d in blocked for d in t.dependencies) and all(d in done for d in t.dependencies)),key=lambda x:(-x.priority,x.task_id)))
    def run_once(self):
        ready=self.ready()
        if not ready: return None
        task=self._set(ready[0],LabTaskState.RUNNING,attempt=ready[0].attempt+1)
        try: finding=self.executor.execute(task)
        except Exception as exc: return self._set(task,LabTaskState.FAILED,payload={"error":str(exc)})
        self.findings[finding.finding_id]=finding
        return self._set(task,LabTaskState.SUCCEEDED)
    def retry(self, task_id):
        task=self.tasks[task_id]
        if task.state is not LabTaskState.FAILED: raise ValueError("only failed tasks can be retried")
        return self._set(task,LabTaskState.READY)
    def block_unreachable(self):
        changed=True
        while changed:
            changed=False
            for task in tuple(self.tasks.values()):
                if task.state in (LabTaskState.SUCCEEDED,LabTaskState.FAILED,LabTaskState.BLOCKED,LabTaskState.CANCELLED): continue
                if any(self.tasks.get(d) and self.tasks[d].state in (LabTaskState.FAILED,LabTaskState.BLOCKED,LabTaskState.CANCELLED) for d in task.dependencies):
                    self._set(task,LabTaskState.BLOCKED); changed=True
        return tuple(self.tasks.values())
    def run(self,max_steps=32):
        out=[]
        for _ in range(max_steps):
            item=self.run_once()
            if item is None: break
            out.append(item); self.block_unreachable()
        return tuple(out)
