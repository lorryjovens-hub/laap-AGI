"""V2.0 bounded AI mathematician orchestration core."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol
from uuid import uuid5, NAMESPACE_URL
from .research_lab import ResearchAgentExecutor, ResearchLab
from .research_planner import ResearchPlanner, ResearchPlan

class RunStatus(StrEnum):
    CREATED="created"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; CANCELLED="cancelled"; BLOCKED="blocked"

@dataclass(frozen=True)
class ResearchObjective:
    objective_id: str
    statement: str
    constraints: dict[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ResearchDecision:
    decision_id: str
    cycle_id: str
    action: str
    rationale: str
    confidence: float=0.0

@dataclass(frozen=True)
class ResearchCycle:
    cycle_id: str
    run_id: str
    ordinal: int
    plan: ResearchPlan
    decisions: tuple[ResearchDecision,...]=()

@dataclass
class MathematicianRun:
    run_id: str
    objective: ResearchObjective
    status: RunStatus=RunStatus.CREATED
    cycles: list[ResearchCycle]=field(default_factory=list)
    max_cycles: int=3
    budget: dict[str,int]=field(default_factory=dict)

class MathematicianExecutor(Protocol):
    def make_lab(self, objective: ResearchObjective) -> ResearchLab: ...

class AIMathematician:
    """Closed-loop coordinator; agent output never becomes mathematical truth."""
    def __init__(self, executor: MathematicianExecutor, planner: ResearchPlanner|None=None):
        self.executor=executor; self.planner=planner or ResearchPlanner(); self.runs={}
    @staticmethod
    def deterministic_run_id(objective_id: str, statement: str) -> str:
        return uuid5(NAMESPACE_URL,f"laap:mathematician:{objective_id}:{statement.strip()}").hex
    def create_run(self, objective: ResearchObjective, max_cycles=3, budget=None, run_id=None):
        if not objective.statement.strip(): raise ValueError("objective statement must not be empty")
        if max_cycles < 1: raise ValueError("max_cycles must be positive")
        rid=run_id or self.deterministic_run_id(objective.objective_id,objective.statement)
        if rid in self.runs: return self.runs[rid]
        run=MathematicianRun(rid,objective,RunStatus.CREATED,[],max_cycles,budget or {})
        self.runs[rid]=run; return run
    def advance(self, run_id, max_steps=32):
        run=self.runs[run_id]
        if run.status in (RunStatus.CANCELLED,RunStatus.SUCCEEDED): return run
        if len(run.cycles)>=run.max_cycles: run.status=RunStatus.BLOCKED; return run
        run.status=RunStatus.RUNNING
        ordinal=len(run.cycles); cycle_id=uuid5(NAMESPACE_URL,f"laap:cycle:{run.run_id}:{ordinal}").hex
        lab=self.executor.make_lab(run.objective)
        plan=self.planner.build(lab,run.run_id,run.objective.statement)
        decision=ResearchDecision(uuid5(NAMESPACE_URL,f"laap:decision:{cycle_id}:start").hex,cycle_id,"execute_plan","Run bounded multi-agent DAG",1.0)
        run.cycles.append(ResearchCycle(cycle_id,run.run_id,ordinal,plan,(decision,)))
        lab.run(max_steps=max_steps)
        if all(t.state.value=="succeeded" for t in lab.tasks.values()): run.status=RunStatus.SUCCEEDED
        elif any(t.state.value=="failed" for t in lab.tasks.values()): run.status=RunStatus.FAILED
        else: run.status=RunStatus.BLOCKED
        return run
    def cancel(self, run_id):
        run=self.runs[run_id]; run.status=RunStatus.CANCELLED; return run
