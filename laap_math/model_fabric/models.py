"""Production-neutral model-fabric contracts.

The fabric separates model identity/capability from historical performance. Historical
signals influence routing but never grant mathematical trust.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Mapping
from ..model_harness.models import MathTaskType

@dataclass(frozen=True)
class ModelCapabilityProfile:
    model_id: str
    task_types: frozenset[MathTaskType]
    formal_systems: frozenset[str]=frozenset()
    max_context_tokens: int=0
    quality_prior: float=0.5
    cost_per_1k_tokens: float=0.0
    latency_prior_ms: float=0.0
    reliability_prior: float=0.5

@dataclass(frozen=True)
class ModelPerformance:
    model_id: str
    task_type: MathTaskType
    attempts: int=0
    successes: int=0
    verified_successes: int=0
    mean_latency_ms: float=0.0
    mean_cost: float=0.0

    @property
    def success_rate(self)->float:
        return self.successes/self.attempts if self.attempts else 0.0
    @property
    def verification_rate(self)->float:
        return self.verified_successes/self.attempts if self.attempts else 0.0

@dataclass(frozen=True)
class ModelInvocation:
    invocation_id: str
    model_id: str
    task_type: MathTaskType
    request_hash: str
    response_hash: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    succeeded: bool
    verified: bool=False
    metadata: Mapping[str,str]=field(default_factory=dict)
