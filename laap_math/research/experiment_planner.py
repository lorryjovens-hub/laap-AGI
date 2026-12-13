from .models import ExperimentPlan
class ExperimentPlanner:
    def __init__(self,default_seeds=(11,23,47,89,131),max_seeds=10): self.default_seeds=tuple(default_seeds)[:max_seeds]
    def plan(self,problem_id,hypothesis_id,benchmark_id,metric,objective,budget_seconds=300,budget_tokens=32000,seeds=None,constraints=()):
        chosen=tuple(seeds) if seeds is not None else self.default_seeds
        if not chosen or len(set(chosen))!=len(chosen): raise ValueError("seeds must be non-empty and unique")
        if budget_seconds<=0 or budget_tokens<=0: raise ValueError("budgets must be positive")
        return ExperimentPlan(f"exp:{problem_id}:{hypothesis_id}",problem_id,hypothesis_id,benchmark_id,metric,chosen,budget_seconds,budget_tokens,objective,tuple(constraints))
