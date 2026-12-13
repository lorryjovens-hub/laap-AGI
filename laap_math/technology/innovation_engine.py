from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .benchmark_runner import BenchmarkRunner
from .capability_memory import CapabilityMemory
from .models import BenchmarkSpec, TechnologyCycle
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

    def execute(self, spec: BenchmarkSpec, baseline, candidate, system: str, evidence_ref: str) -> InnovationRun:
        run = self.runner.run(spec, baseline, candidate, evidence_ref)
        result = self.runner.to_result(run)
        # CapabilityMemory is populated after the technology engine records a verified result.
        return result
