from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import uuid4

@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id: str
    benchmark_id: str
    algorithm_id: str
    parameters: dict[str, Any] = field(default_factory=dict)
    seed: int = 0
    budget: dict[str, float] = field(default_factory=dict)

@dataclass(frozen=True)
class ExperimentArtifact:
    experiment_id: str
    status: str
    metrics: dict[str, float]
    artifact_refs: tuple[str, ...] = ()
    error: str | None = None

class AlgorithmSandbox:
    """Deterministic, in-process contract for isolated algorithm experiments.

    Production deployment should execute handlers in a separately sandboxed worker.
    """
    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[ExperimentSpec], dict[str, float]]] = {}

    def register(self, algorithm_id: str, handler: Callable[[ExperimentSpec], dict[str, float]]) -> None:
        self._handlers[algorithm_id] = handler

    def run(self, spec: ExperimentSpec) -> ExperimentArtifact:
        handler = self._handlers.get(spec.algorithm_id)
        if handler is None:
            return ExperimentArtifact(spec.experiment_id, "rejected", {}, error="algorithm handler not registered")
        try:
            metrics = handler(spec)
            if not all(isinstance(v, (int, float)) for v in metrics.values()):
                raise ValueError("metrics must be numeric")
            return ExperimentArtifact(spec.experiment_id, "completed", {k: float(v) for k, v in metrics.items()})
        except Exception as exc:
            return ExperimentArtifact(spec.experiment_id, "failed", {}, error=str(exc))
