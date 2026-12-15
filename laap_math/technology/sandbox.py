from __future__ import annotations
from dataclasses import dataclass, field
from time import time
from math import isfinite
from typing import Any, Callable

@dataclass(frozen=True)
class ExperimentArtifact:
    artifact_id: str
    benchmark_id: str
    status: str
    metrics: dict[str, float]
    evidence_refs: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class SandboxPolicy:
    max_runtime_seconds: float = 300.0
    max_memory_mb: int = 4096
    network_enabled: bool = False
    production_mutation: bool = False

class AlgorithmSandbox:
    """Isolated execution contract for candidate algorithms.

    The first implementation is executor-injected: production runners can
    provide a container/worker executor without coupling the research layer
    to Docker, Kubernetes, or a particular model provider.
    """
    def __init__(self, policy: SandboxPolicy | None = None):
        self.policy = policy or SandboxPolicy()

    def run(self, benchmark_id: str, executor: Callable[[], dict[str, float]]) -> ExperimentArtifact:
        if self.policy.production_mutation:
            raise PermissionError("production mutation is forbidden in research sandbox")
        started = time()
        metrics = executor()
        elapsed = time() - started
        if elapsed > self.policy.max_runtime_seconds:
            raise TimeoutError("sandbox runtime budget exceeded")
        if not all(isinstance(v, (int, float)) for v in metrics.values()):
            raise TypeError("sandbox metrics must be numeric")
        if not all(isfinite(float(v)) for v in metrics.values()):
            raise ValueError("sandbox metrics must be finite")
        return ExperimentArtifact(
            artifact_id=f"artifact:{benchmark_id}",
            benchmark_id=benchmark_id,
            status="completed",
            metrics={k: float(v) for k, v in metrics.items()},
            metadata={"runtime_seconds": elapsed, "network_enabled": self.policy.network_enabled},
        )
