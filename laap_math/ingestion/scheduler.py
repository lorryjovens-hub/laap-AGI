"""Durable-oriented source scheduler with per-source quotas and concurrency."""
from __future__ import annotations
from dataclasses import dataclass, field
from time import monotonic, sleep
from threading import Lock

@dataclass(frozen=True)
class SourcePolicy:
    source_id: str
    max_records_per_run: int = 100
    min_interval_seconds: float = 1.0
    max_failures: int = 3
    enabled: bool = True

@dataclass
class SchedulerState:
    failures: int = 0
    last_started: float = 0.0
    runs: int = 0

class SourceScheduler:
    def __init__(self, policies: list[SourcePolicy]) -> None:
        self.policies = {p.source_id: p for p in policies}
        self.state: dict[str, SchedulerState] = {p.source_id: SchedulerState() for p in policies}
        self._lock = Lock()

    def acquire(self, source_id: str) -> SourcePolicy:
        with self._lock:
            policy = self.policies[source_id]
            state = self.state[source_id]
            if not policy.enabled:
                raise RuntimeError(f"source disabled: {source_id}")
            if state.failures >= policy.max_failures:
                raise RuntimeError(f"source circuit open: {source_id}")
            wait = policy.min_interval_seconds - (monotonic() - state.last_started)
            if wait > 0:
                sleep(wait)
            state.last_started = monotonic()
            state.runs += 1
            return policy

    def success(self, source_id: str) -> None:
        with self._lock:
            self.state[source_id].failures = 0

    def failure(self, source_id: str) -> None:
        with self._lock:
            self.state[source_id].failures += 1
