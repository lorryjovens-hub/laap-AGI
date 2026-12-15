from typing import Protocol
from .models import ExperimentPlan,WorkerResult
class ResearchWorker(Protocol):
    async def execute(self,plan:ExperimentPlan,role:str)->WorkerResult: ...
class IsolatedWorkerGuard:
    def __init__(self,network_enabled=False,production_mutation=False,max_runtime_seconds=300):
        self.network_enabled=network_enabled; self.production_mutation=production_mutation; self.max_runtime_seconds=max_runtime_seconds
    def validate(self,plan):
        if self.network_enabled: raise ValueError("network access must remain disabled")
        if self.production_mutation: raise ValueError("production mutation is forbidden")
        if plan.budget_seconds>self.max_runtime_seconds: raise ValueError("experiment exceeds worker runtime budget")
