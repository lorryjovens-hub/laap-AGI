from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .benchmark_runner import BenchmarkRunner
from .capability_memory import CapabilityMemory
from .models import BenchmarkSpec, TechnologyCycle, BenchmarkResult, CapabilityDelta
from .capability import capability_delta
from .sandbox import AlgorithmSandbox, SandboxPolicy

@dataclass(frozen=True)
class InnovationRun:
    cycle: TechnologyCycle
    artifact_id: str
    capability_snapshot_id: str

class AIAlgorithmInnovationLab:
    """End-to-end controlled loop: hypothesis -> benchmark -> capability memory."""
    def __init__(self):
        self.sandbox = AlgorithmSandbox(SandboxPolicy())
        self.runner = BenchmarkRunner()
        self.capabilities = CapabilityMemory()

    def execute(self, spec: BenchmarkSpec, baseline, candidate, system: str, evidence_ref: str) -> BenchmarkResult:
        run = self.runner.run(spec, baseline, candidate, evidence_ref)
        return self.runner.to_result(run)

    def record_capability(self, result: BenchmarkResult, system: str) -> CapabilityDelta:
        delta = capability_delta(result)
        self.capabilities.from_delta(delta, system)
        return delta
