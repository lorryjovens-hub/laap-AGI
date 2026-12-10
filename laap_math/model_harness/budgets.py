from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class ModelBudget:
    max_requests: int = 4
    max_output_tokens: int = 4096
    max_total_output_tokens: int = 8192
    max_latency_ms: float = 120_000.0
    def __post_init__(self):
        if self.max_requests < 0 or self.max_output_tokens < 0 or self.max_total_output_tokens < 0 or self.max_latency_ms < 0:
            raise ValueError("model budgets must be non-negative")

@dataclass
class BudgetState:
    requests: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    def admit(self, budget: ModelBudget, requested_tokens: int) -> bool:
        return (
            self.requests < budget.max_requests
            and requested_tokens <= budget.max_output_tokens
            and self.output_tokens + requested_tokens <= budget.max_total_output_tokens
            and self.latency_ms <= budget.max_latency_ms
        )
    def record(self, output_tokens: int, latency_ms: float) -> None:
        self.requests += 1
        self.output_tokens += max(0, output_tokens)
        self.latency_ms += max(0.0, latency_ms)
