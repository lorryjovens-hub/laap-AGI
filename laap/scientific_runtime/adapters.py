from __future__ import annotations
import hashlib, json, threading, asyncio
from dataclasses import dataclass
from typing import Any, Callable, Protocol
from .execution import ExecutionArtifact, ExecutionKind, ExecutionRequest

class ProductionExecutor(Protocol):
    verification_mode: str
    def execute(self, request: ExecutionRequest) -> ExecutionArtifact: ...

def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str, separators=(",", ":")).encode()).hexdigest()

@dataclass
class CallableScientificExecutor:
    kind: ExecutionKind
    handler: Callable[[ExecutionRequest], dict[str, Any]]
    verification_mode: str = "production"
    def execute(self, request: ExecutionRequest) -> ExecutionArtifact:
        if request.network_enabled:
            raise ValueError("network execution is disabled by the scientific runtime")
        result = self.handler(request)
        if not isinstance(result, dict):
            raise TypeError("scientific adapter must return a dictionary")
        status = str(result.get("status", "failed"))
        evidence = dict(result.get("evidence") or {})
        evidence.setdefault("verification_mode", self.verification_mode)
        evidence.setdefault("execution_kind", self.kind.value)
        evidence.setdefault("result_digest", _digest(result.get("result", result)))
        digest = _digest({"request": request.__dict__, "result": result})
        return ExecutionArtifact(f"artifact:{digest[:16]}", request.task_id, self.kind, status, digest, evidence)

@dataclass
class LeanProductionExecutor:
    worker: Any
    verification_mode: str = "kernel"
    def execute(self, request: ExecutionRequest) -> ExecutionArtifact:
        source = str(request.payload.get("lean_source", ""))
        if not source.strip():
            raise ValueError("lean_source is required for a proof execution")
        async def run():
            return await self.worker.verify(source)
        box, errors = [], []
        def target():
            try: box.append(asyncio.run(run()))
            except BaseException as exc: errors.append(exc)
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        thread.join(timeout=max(1, request.max_runtime_seconds) + 5)
        if thread.is_alive(): raise TimeoutError("Lean worker adapter timed out")
        if errors: raise errors[0]
        result = box[0]
        evidence = dict(getattr(result, "evidence", {}) or {})
        evidence["verification_mode"] = self.verification_mode
        evidence["domain"] = "lean"
        raw_status = getattr(result, "status", "failed")
        evidence["status"] = getattr(raw_status, "value", str(raw_status)).lower()
        digest = _digest({"task_id": request.task_id, "lean_source": source, "evidence": evidence})
        status = "kernel_verified" if evidence["status"] == "kernel_verified" else "failed"
        return ExecutionArtifact(f"artifact:{digest[:16]}", request.task_id, ExecutionKind.PROOF, status, digest, evidence)

@dataclass
class BenchmarkProductionExecutor:
    runner: Any
    spec: Any
    baseline: Callable[[int], float]
    candidate: Callable[[int], float]
    verification_mode: str = "production"
    def execute(self, request: ExecutionRequest) -> ExecutionArtifact:
        run = self.runner.run(self.spec, self.baseline, self.candidate, f"execution:{request.task_id}")
        result = self.runner.to_result(run)
        evidence = {"verification_mode": self.verification_mode, "benchmark_id": result.benchmark_id,
                    "metric": result.metric, "baseline_scores": list(run.baseline_scores),
                    "candidate_scores": list(run.candidate_scores), "seed_scores": list(result.seed_scores),
                    "evidence_refs": list(result.evidence_refs), "status": "verified"}
        digest = _digest(evidence)
        return ExecutionArtifact(f"artifact:{digest[:16]}", request.task_id, ExecutionKind.BENCHMARK, "verified", digest, evidence)

@dataclass
class SimulationProductionExecutor:
    handler: Callable[[ExecutionRequest], dict[str, Any]]
    verification_mode: str = "production"
    def execute(self, request: ExecutionRequest) -> ExecutionArtifact:
        result = self.handler(request)
        if not isinstance(result, dict): raise TypeError("simulation adapter must return a dictionary")
        evidence = dict(result.get("evidence") or {})
        evidence.setdefault("verification_mode", self.verification_mode)
        evidence.setdefault("status", "verified")
        digest = _digest({"request": request.__dict__, "result": result})
        return ExecutionArtifact(f"artifact:{digest[:16]}", request.task_id, ExecutionKind.SIMULATION, evidence["status"], digest, evidence)

class ProductionWorkerRegistry:
    def __init__(self):
        self._executors: dict[ExecutionKind, ProductionExecutor] = {}
    def register(self, kind: ExecutionKind, executor: ProductionExecutor) -> None:
        if str(getattr(executor, "verification_mode", "production")) == "reference":
            raise ValueError("reference executors cannot be registered as production workers")
        self._executors[kind] = executor
    def get(self, kind: ExecutionKind) -> ProductionExecutor | None:
        return self._executors.get(kind)
    def kinds(self) -> tuple[str, ...]:
        return tuple(sorted(kind.value for kind in self._executors))
