from __future__ import annotations

from dataclasses import dataclass
import time


@dataclass
class RuntimeMetrics:
    requests: int = 0
    jobs_enqueued: int = 0
    jobs_succeeded: int = 0
    jobs_failed: int = 0
    evidence_verified: int = 0

    def snapshot(self) -> dict[str, int]:
        return self.__dict__.copy()


class MetricsRegistry:
    """Dependency-free metrics core; OpenTelemetry/Prometheus adapters can consume snapshots."""

    def __init__(self):
        self.metrics = RuntimeMetrics()
        self.started_at = time.time()

    def record_request(self) -> None:
        self.metrics.requests += 1

    def snapshot(self) -> dict:
        return {**self.metrics.snapshot(), "uptime_seconds": round(time.time() - self.started_at, 3)}
