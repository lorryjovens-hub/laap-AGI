from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol
from .budgets import BudgetState, ModelBudget
from .models import MathModelSpec, ModelRequest, ModelResponse
from .router import MathModelRouter

class MathModelAdapter(Protocol):
    async def generate(self, request: ModelRequest) -> ModelResponse: ...

@dataclass(frozen=True)
class HarnessResult:
    model: MathModelSpec
    response: ModelResponse
    budget_requests: int
    budget_output_tokens: int

class MathModelRuntime:
    """Executes routed math models without granting model output mathematical trust."""
    def __init__(self, router: MathModelRouter, adapters: dict[str, MathModelAdapter], budget: ModelBudget | None = None):
        self.router=router
        self.adapters=dict(adapters)
        self.budget=budget or ModelBudget()
        self.state=BudgetState()

    async def generate(self, request: ModelRequest, preferred: str|None=None) -> HarnessResult:
        model=self.router.select(request,preferred)
        adapter=self.adapters.get(model.model_id)
        if adapter is None:
            raise LookupError(f"no adapter configured for model: {model.model_id}")
        if not self.state.admit(self.budget,request.max_tokens):
            raise RuntimeError("math model budget exhausted")
        response=await adapter.generate(request)
        self.state.record(response.output_tokens,response.latency_ms)
        if self.state.output_tokens > self.budget.max_total_output_tokens or self.state.requests > self.budget.max_requests:
            raise RuntimeError("math model budget exceeded")
        return HarnessResult(model,response,self.state.requests,self.state.output_tokens)
