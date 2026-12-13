"""Canonical experiment contracts for mathematical research.

Experiments are reproducible research records, not proof certificates. A result may
produce SUPPORT or COUNTEREXAMPLE evidence, but mathematical verification remains
the responsibility of an explicit trusted verifier.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping
from ..identity import make_identity

class ExperimentKind(StrEnum):
    SYMBOLIC="symbolic"
    NUMERICAL="numerical"
    RANDOM_SEARCH="random_search"
    EXHAUSTIVE="exhaustIVE"
    COUNTEREXAMPLE="counterexample"
    PARAMETER_SWEEP="parameter_sweep"
    SIMULATION="simulation"
    VISUALIZATION="visualization"

class ExperimentStatus(StrEnum):
    CREATED="created"
    RUNNING="running"
    SUCCEEDED="succeeded"
    FAILED="failed"
    CANCELLED="cancelled"

@dataclass(frozen=True)
class ExperimentSpec:
    spec_id: str
    objective_id: str
    hypothesis_id: str | None
    kind: ExperimentKind
    operation: str
    parameters: Mapping[str, Any] = field(default_factory=dict)
    seed: int | None = None
    tool_id: str = "reference"
    tool_version: str = "unknown"
    environment_hash: str | None = None
    timeout_seconds: float = 60.0

    @classmethod
    def create(cls, objective_id: str, kind: ExperimentKind, operation: str, *,
               hypothesis_id: str | None = None, parameters: Mapping[str, Any] | None = None,
               seed: int | None = None, tool_id: str = "reference",
               tool_version: str = "unknown", environment_hash: str | None = None,
               timeout_seconds: float = 60.0) -> "ExperimentSpec":
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if not isinstance(kind, ExperimentKind):\n            kind = ExperimentKind(kind)\n        params = dict(parameters or {})
        ident = make_identity("experiment", "spec", {
            "objective_id": objective_id, "hypothesis_id": hypothesis_id,
            "kind": kind.value, "operation": operation, "parameters": params,
            "seed": seed, "tool_id": tool_id, "tool_version": tool_version,
            "environment_hash": environment_hash, "timeout_seconds": timeout_seconds,
        })
        return cls(str(ident), objective_id, hypothesis_id, kind, operation, params,
                   seed, tool_id, tool_version, environment_hash, timeout_seconds)

@dataclass(frozen=True)
class ExperimentObservation:
    key: str
    value: Any
    input_hash: str
    output_hash: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class ExperimentRun:
    run_id: str
    spec_id: str
    status: ExperimentStatus
    started_at: str
    finished_at: str | None = None
    observations: tuple[ExperimentObservation, ...] = ()
    error: str | None = None

@dataclass(frozen=True)
class ExperimentResult:
    run_id: str
    status: ExperimentStatus
    supports_hypothesis: bool | None
    counterexample_found: bool
    observations: tuple[ExperimentObservation, ...] = ()
    summary: str = ""
    result_hash: str = ""
    evidence_id: str | None = None
    failure_id: str | None = None
