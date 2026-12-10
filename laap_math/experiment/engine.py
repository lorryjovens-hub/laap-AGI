"""Sandbox-agnostic experiment execution boundary."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any, Callable
from uuid import uuid4
from .models import ExperimentSpec, ExperimentRun, ExperimentResult, ExperimentStatus, ExperimentObservation

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=repr).encode()).hexdigest()

class ExperimentRunner(ABC):
    @abstractmethod
    def run(self, spec: ExperimentSpec) -> tuple[tuple[ExperimentObservation, ...], str, bool | None, bool]:
        """Return observations, summary, support flag, counterexample flag."""

class DeterministicExperimentRunner(ExperimentRunner):
    """Reference runner.

    operation is looked up from a caller-supplied allowlist. No arbitrary code is
    evaluated here; production runners should delegate to a sandboxed tool adapter.
    """
    def __init__(self, operations: dict[str, Callable[[ExperimentSpec], dict[str, Any]]] | None = None):
        self.operations = operations or {}

    def register(self, name: str, operation: Callable[[ExperimentSpec], dict[str, Any]]) -> None:
        if not name or name in self.operations:
            raise ValueError("operation name must be non-empty and unique")
        self.operations[name] = operation

    def run(self, spec: ExperimentSpec) -> tuple[tuple[ExperimentObservation, ...], str, bool | None, bool]:
        op = self.operations.get(spec.operation)
        if op is None:
            raise ValueError(f"operation is not registered: {spec.operation}")
        raw = op(spec)
        observations=[]
        for key in sorted(raw):
            value=raw[key]
            ih=_digest({"parameters":dict(spec.parameters),"seed":spec.seed})
            oh=_digest(value)
            observations.append(ExperimentObservation(key, value, ih, oh))
        counterexample = any(
            isinstance(o.value, dict) and bool(o.value.get("counterexample", False))
            for o in observations
        )
        supports = None if counterexample else (
            all(not (isinstance(o.value, dict) and o.value.get("supports") is False) for o in observations)
        )
        return tuple(observations), f"operation={spec.operation}; observations={len(observations)}", supports, counterexample

class ExperimentEngine:
    def __init__(self, runner: ExperimentRunner):
        self.runner=runner
        self.runs: dict[str, ExperimentRun] = {}
        self.results: dict[str, ExperimentResult] = {}

    def execute(self, spec: ExperimentSpec, *, run_id: str | None = None) -> ExperimentResult:
        rid=run_id or uuid4().hex
        if rid in self.results:
            return self.results[rid]
        started=_now()
        self.runs[rid]=ExperimentRun(rid, spec.spec_id, ExperimentStatus.RUNNING, started)
        try:
            observations, summary, supports, counterexample = self.runner.run(spec)
            result_hash=_digest({
                "run_id":rid, "spec_id":spec.spec_id,
                "observations":[o.__dict__ for o in observations],
                "summary":summary, "supports":supports, "counterexample":counterexample,
            })
            result=ExperimentResult(rid, ExperimentStatus.SUCCEEDED, supports, counterexample,
                                    observations, summary, result_hash)
            self.runs[rid]=ExperimentRun(rid, spec.spec_id, ExperimentStatus.SUCCEEDED,
                                         started, _now(), observations)
        except Exception as exc:
            result=ExperimentResult(rid, ExperimentStatus.FAILED, None, False, summary=str(exc),
                                    result_hash=_digest({"run_id":rid,"error":str(exc)}))
            self.runs[rid]=ExperimentRun(rid, spec.spec_id, ExperimentStatus.FAILED,
                                         started, _now(), error=str(exc))
        self.results[rid]=result
        return result
