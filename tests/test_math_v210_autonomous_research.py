import pytest
from laap_math.research import AutonomousResearchEngine
from laap_math.research.agent import ResearchAgent
from laap_math.research.experiment_planner import ExperimentPlanner
from laap_math.research.models import WorkerResult,ExperimentStatus

class Worker:
    async def execute(self,plan,role):
        return WorkerResult(plan.experiment_id,"worker-1",ExperimentStatus.COMPLETED,{plan.metric:1.2},("artifact:1",),("evidence:1",),1.2)

def test_planner_reproducible_seeds():
    p=ResearchAgent(ExperimentPlanner()).propose("p1","h1","b1","accuracy","test")
    assert p.seeds==(11,23,47,89,131)

def test_statistics_gate():
    from laap_math.research.statistics import StatisticalEvaluator
    e=StatisticalEvaluator().evaluate("accuracy",[1,1,1,1],[1.2,1.2,1.2,1.2])
    assert e.significant
    assert e.absolute_delta==pytest.approx(.2)

@pytest.mark.asyncio
async def test_engine_evidence_gate():
    engine=AutonomousResearchEngine()
    plan=ResearchAgent(ExperimentPlanner()).propose("p1","h1","b1","accuracy","test")
    run=await engine.execute("run1",plan,Worker(),[1,1,1,1],[1.2,1.2,1.2,1.2])
    assert run.status=="accepted"
    assert run.evidence_id
