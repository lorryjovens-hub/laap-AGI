from dataclasses import dataclass
from .experiment_planner import ExperimentPlanner
@dataclass
class ResearchAgent:
    planner: ExperimentPlanner
    def propose(self,problem_id,hypothesis_id,benchmark_id,metric,objective,seeds=None):
        return self.planner.plan(problem_id,hypothesis_id,benchmark_id,metric,objective,seeds=seeds)
