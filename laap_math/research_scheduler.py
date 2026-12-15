"""V3.0 frontier-driven research scheduler and execution-plan contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
from datetime import datetime, timezone
from typing import Mapping, Iterable
from .discovery_engine import DiscoveryCandidate
from .frontier import FrontierScore
from .model_fabric import ModelFabric
from .model_harness.models import ModelRequest, MathTaskType
from .research_queue import ResearchQueue, QueueItem
from .research_swarm_v24 import ResearchAgentRole, SwarmTaskPlanner

class ResearchJobKind(StrEnum):
    DISCOVERY="discovery"; LITERATURE="literature"; PROOF_SEARCH="proof_search"; FORMALIZATION="formalization"; COUNTEREXAMPLE="counterexample"; EXPERIMENT="experiment"; SYNTHESIS="synthesis"
class ResearchJobStatus(StrEnum):
    CREATED="created"; QUEUED="queued"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; CANCELLED="cancelled"; BLOCKED="blocked"; RETRYING="retrying"

_ROLE_KIND={ResearchAgentRole.LITERATURE:ResearchJobKind.LITERATURE,ResearchAgentRole.COUNTEREXAMPLE:ResearchJobKind.COUNTEREXAMPLE,ResearchAgentRole.PROOF:ResearchJobKind.PROOF_SEARCH,ResearchAgentRole.FORMALIZER:ResearchJobKind.FORMALIZATION,ResearchAgentRole.SYNTHESIZER:ResearchJobKind.SYNTHESIS}
_TASK_TYPE={ResearchJobKind.LITERATURE:MathTaskType.THEOREM_RETRIEVAL,ResearchJobKind.COUNTEREXAMPLE:MathTaskType.COUNTEREXAMPLE,ResearchJobKind.PROOF_SEARCH:MathTaskType.PROOF_SEARCH,ResearchJobKind.FORMALIZATION:MathTaskType.FORMALIZATION,ResearchJobKind.SYNTHESIS:MathTaskType.SYNTHESIS}

@dataclass(frozen=True)
class ResearchJob:
    job_id:str; objective_id:str; candidate_id:str; kind:ResearchJobKind; task_type:MathTaskType
    priority:int; dependencies:tuple[str,...]=(); model_id:str|None=None; agent_role:str|None=None
    status:ResearchJobStatus=ResearchJobStatus.CREATED; attempt:int=0; budget:Mapping[str,int]=field(default_factory=dict)
    rationale:tuple[str,...]=()

@dataclass(frozen=True)
class ResearchExecutionPlan:
    plan_id:str; objective_id:str; candidate_id:str; jobs:tuple[ResearchJob,...]; frontier_score:float
    model_id:str|None; digest:str
    @staticmethod
    def digest_for(jobs:Iterable[ResearchJob])->str:
        raw="\n".join(j.job_id+"|"+j.kind.value+"|"+",".join(j.dependencies)+"|"+str(j.model_id) for j in jobs)
        return sha256(raw.encode()).hexdigest()

@dataclass(frozen=True)
class ResearchSchedulerDecision:
    candidate_id:str; frontier_score:float; selected_model:str|None; priority:int; rationale:tuple[str,...]

class ResearchScheduler:
    def __init__(self, frontier, model_fabric:ModelFabric, queue:ResearchQueue|None=None, swarm_planner:SwarmTaskPlanner|None=None):
        self.frontier=frontier; self.model_fabric=model_fabric; self.queue=queue; self.swarm_planner=swarm_planner or SwarmTaskPlanner()
    def _priority(self, score:float)->int:
        return 1000 if score>=.85 else 750 if score>=.65 else 500 if score>=.4 else 250
    def plan(self, objective_id:str, candidate:DiscoveryCandidate, frontier_score:FrontierScore, request:ModelRequest)->ResearchExecutionPlan:
        try: sel=self.model_fabric.select(request)
        except LookupError: sel=None
        run_id=f"plan_{candidate.candidate_id[:16]}"
        tasks=self.swarm_planner.build(run_id,candidate.statement)
        jobs=[]
        task_job={}
        for t in tasks:
            k=_ROLE_KIND.get(t.role,ResearchJobKind.DISCOVERY); tt=_TASK_TYPE.get(k,request.task_type)
            jid=sha256(f"{objective_id}|{candidate.candidate_id}|{k.value}|{t.task_id}".encode()).hexdigest()[:24]
            task_job[t.task_id]=jid
        for t in tasks:
            k=_ROLE_KIND.get(t.role,ResearchJobKind.DISCOVERY); tt=_TASK_TYPE.get(k,request.task_type)
            jid=task_job[t.task_id]; deps=tuple(task_job[d] for d in t.dependencies)
            jobs.append(ResearchJob(jid,objective_id,candidate.candidate_id,k,tt,max(1,self._priority(frontier_score.total)+t.priority-100),deps,sel.model_id if sel else None,t.role.value,ResearchJobStatus.CREATED,0,{"max_steps":8,"max_tool_calls":16},tuple(sel.rationale if sel else ("no compatible model selected",))))
        digest=ResearchExecutionPlan.digest_for(jobs)
        return ResearchExecutionPlan(f"plan_{digest[:24]}",objective_id,candidate.candidate_id,tuple(jobs),frontier_score.total,sel.model_id if sel else None,digest)
    def enqueue(self, plan:ResearchExecutionPlan)->int:
        if self.queue is None: raise RuntimeError("research queue is not configured")
        count=0; now=datetime.now(timezone.utc)
        for j in plan.jobs:
            if j.dependencies: continue
            self.queue.enqueue(QueueItem(j.job_id,now,max_attempts=3,idempotency_key=plan.digest)); count+=1
        return count
