from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Sequence

class MathTaskType(str, Enum):
    THEOREM_RETRIEVAL="theorem_retrieval"
    PROOF_SEARCH="proof_search"
    FORMALIZATION="formalization"
    PROOF_REPAIR="proof_repair"
    CONJECTURE_GENERATION="conjecture_generation"
    COUNTEREXAMPLE="counterexample"
    CRITIQUE="critique"
    SYNTHESIS="synthesis"

@dataclass(frozen=True)
class MathModelCapability:
    task_types: frozenset[MathTaskType]=frozenset()
    formal_systems: frozenset[str]=frozenset()
    max_context_tokens: int=0
    tool_calling: bool=False
    local: bool=False

@dataclass(frozen=True)
class MathModelSpec:
    model_id: str
    provider: str
    capability: MathModelCapability
    cost_class: str="unknown"
    metadata: Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ModelRequest:
    task_type: MathTaskType
    prompt: str
    context: str=""
    formal_system: str|None=None
    max_tokens: int=4096
    metadata: Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ModelResponse:
    model_id: str
    text: str
    latency_ms: float=0.0
    input_tokens: int=0
    output_tokens: int=0
    metadata: Mapping[str,Any]=field(default_factory=dict)
