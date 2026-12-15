from __future__ import annotations
from dataclasses import dataclass
from .models import CapabilityDelta

@dataclass(frozen=True)
class CapabilitySnapshot:
    snapshot_id: str
    system: str
    metrics: dict[str, float]
    source_cycle: str

class CapabilityMemory:
    def __init__(self):
        self.snapshots: list[CapabilitySnapshot] = []

    def record(self, snapshot: CapabilitySnapshot) -> CapabilitySnapshot:
        self.snapshots.append(snapshot)
        return snapshot

    def latest(self, system: str) -> CapabilitySnapshot | None:
        for snapshot in reversed(self.snapshots):
            if snapshot.system == system:
                return snapshot
        return None

    def history(self, system: str) -> tuple[CapabilitySnapshot, ...]:
        return tuple(s for s in self.snapshots if s.system == system)

    def from_delta(self, delta: CapabilityDelta, system: str) -> CapabilitySnapshot:
        return self.record(CapabilitySnapshot(
            snapshot_id=f"capability:{len(self.snapshots)+1}",
            system=system,
            metrics={delta.metric: delta.candidate_score},
            source_cycle=delta.benchmark_id,
        ))

    def apply_delta(self, system: str, delta: CapabilityDelta) -> CapabilitySnapshot:
        previous = self.latest(system)
        metrics = dict(previous.metrics) if previous else {}
        metrics[delta.metric] = delta.candidate_score
        return self.record(CapabilitySnapshot(
            snapshot_id=f"capability:{len(self.snapshots)+1}",
            system=system,
            metrics=metrics,
            source_cycle=delta.benchmark_id,
        ))
