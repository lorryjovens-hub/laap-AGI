from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class WorkerKind(str, Enum):
    CPU = "cpu"
    GPU = "gpu"
    TPU = "tpu"


@dataclass(frozen=True)
class WorkerCapability:
    worker_id: str
    kind: WorkerKind
    cpu_cores: int = 1
    memory_mb: int = 1024
    gpu_count: int = 0
    network_enabled: bool = False


@dataclass(frozen=True)
class WorkerLease:
    job_id: str
    worker_id: str
    expires_at: str


class WorkerExecutor(Protocol):
    """Execution boundary. Implementations must enforce sandbox policy."""

    def execute(self, job_id: str, payload: dict, capability: WorkerCapability) -> dict: ...


class LocalWorkerExecutor:
    """Deterministic in-process adapter for development and CI.

    It never grants network access and delegates actual execution to an injected
    callable, making Docker/microVM execution a replaceable implementation.
    """

    def __init__(self, handler):
        self.handler = handler

    def execute(self, job_id: str, payload: dict, capability: WorkerCapability) -> dict:
        if capability.network_enabled:
            raise PermissionError("network-enabled workers are forbidden by default")
        return self.handler(job_id, payload, capability)
