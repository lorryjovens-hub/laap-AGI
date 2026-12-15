from dataclasses import dataclass
from .agent import ResearchAgent
from .evidence import EvidenceStore
from .models import ResearchRun,ExperimentStatus
from .pareto import pareto_frontier
from .statistics import StatisticalEvaluator
from .worker_protocol import IsolatedWorkerGuard
@dataclass
class AutonomousResearchEngine:
    def __init__(self,agent=None,evaluator=None,evidence=None,guard=None):
        from .experiment_planner import ExperimentPlanner
        self.agent=agent or ResearchAgent(ExperimentPlanner()); self.evaluator=evaluator or StatisticalEvaluator(); self.evidence=evidence or EvidenceStore(); self.guard=guard or IsolatedWorkerGuard(); self.runs={}
    async def execute(self,run_id,plan,worker,baseline_scores,candidate_scores):
        self.guard.validate(plan)
        result=await worker.execute(plan,"research-worker")
        if result.status is not ExperimentStatus.COMPLETED: raise RuntimeError(result.error or "worker did not complete")
        evaluation=self.evaluator.evaluate(plan.metric,baseline_scores,candidate_scores)
        evidence=self.evidence.record(result,evaluation)
        accepted=evaluation.reproducible and evaluation.significant and all(evidence.checks.values())
        delta={plan.metric:evaluation.absolute_delta} if accepted else {}
        run=ResearchRun(run_id,plan.problem_id,plan.experiment_id,"accepted" if accepted else "rejected",evaluation,evidence.evidence_id,delta,None,{"gate":"statistical+evidence"})
        self.runs[run_id]=run; return run
    def frontier(self,points,maximize): return pareto_frontier(points,maximize)
