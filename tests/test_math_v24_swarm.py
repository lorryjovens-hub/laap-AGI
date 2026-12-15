from __future__ import annotations
import asyncio
from laap_math.research_lab import AgentFinding, ResearchAgentRole
from laap_math.research_swarm_v24 import ResearchSwarm, SwarmBudget, SwarmLeaseManager, SwarmTaskPlanner, SwarmTaskState

class DummyExecutor:
    async def execute(self, task, context=""):
        return AgentFinding(f"{task.task_id}:finding", task.task_id, "proposal", f"finding for {task.role.value}", (), 0.8, {"context": context})

def test_planner_is_deterministic_and_dependency_safe():
    planner=SwarmTaskPlanner()
    a=planner.build("run-1","Study P"); b=planner.build("run-1","Study P")
    assert [x.task_id for x in a]==[x.task_id for x in b]
    assert len(a)==7
    assert all(t.task_id not in t.dependencies for t in a)

def test_swarm_respects_parallelism_and_completes():
    swarm=ResearchSwarm(DummyExecutor(),SwarmBudget(max_tasks=16,max_parallel=3,max_agent_calls=16,max_steps=16))
    for task in SwarmTaskPlanner().build("run-2","Study Q"): swarm.add_task(task)
    result=asyncio.run(swarm.run())
    assert result.state=="completed"
    assert len(swarm.findings)==7
    assert all(t.state is SwarmTaskState.SUCCEEDED for t in swarm.tasks.values())

def test_duplicate_lease_is_rejected():
    leases=SwarmLeaseManager()
    assert leases.acquire(ResearchAgentRole.EXPLORER,"same","task-a","w1") is not None
    assert leases.acquire(ResearchAgentRole.EXPLORER,"same","task-b","w2") is None
    leases.release("task-a")
    assert leases.acquire(ResearchAgentRole.EXPLORER,"same","task-b","w2") is not None

def test_failure_blocks_dependents_and_records_failure():
    class Failing:
        async def execute(self, task, context=""):
            if task.role is ResearchAgentRole.EXPLORER: raise RuntimeError("exploration failed")
            return AgentFinding(f"{task.task_id}:finding",task.task_id,"proposal","ok",(),0.5,{})
    swarm=ResearchSwarm(Failing(),SwarmBudget(max_tasks=16,max_parallel=3,max_agent_calls=16,max_steps=16))
    for task in SwarmTaskPlanner().build("run-3","Study R"): swarm.add_task(task)
    asyncio.run(swarm.run())
    explorer=next(t for t in swarm.tasks.values() if t.role is ResearchAgentRole.EXPLORER)
    assert explorer.state is SwarmTaskState.FAILED
    assert any(t.state is SwarmTaskState.BLOCKED for t in swarm.tasks.values())
    assert swarm.errors

def test_consensus_is_contextual_not_verified():
    swarm=ResearchSwarm(DummyExecutor())
    task=SwarmTaskPlanner().build("run-4","Study S")[0]; swarm.add_task(task)
    asyncio.run(swarm.run())
    consensus=swarm.consensus(task.task_id)
    assert consensus.status=="contextual"
    assert consensus.confidence==0.8
