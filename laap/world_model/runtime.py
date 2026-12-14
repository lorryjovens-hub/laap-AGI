from __future__ import annotations

from pathlib import Path
from threading import RLock

from laap.realtime_cognition.models import ObservationEvent
from .engine import TemporalWorldModel
from .predictor import ConstantVelocityPredictor
from .store import SQLiteObservationStore


class PersistentWorldModelRuntime:
    """SQLite-backed event log plus replayable temporal world model."""

    def __init__(self, database: str | Path, *,
                 model: TemporalWorldModel | None = None,
                 predictor: ConstantVelocityPredictor | None = None):
        self.store = SQLiteObservationStore(database)
        self.model = model or TemporalWorldModel()
        self.predictor = predictor or ConstantVelocityPredictor()
        self._lock = RLock()
        for event in self.store.load_events():
            self.model.apply(event)

    def observe(self, event: ObservationEvent) -> dict:
        event.validate()
        with self._lock:
            # Reject stale source sequences before they enter the durable log.
            current_sequence = self.model.snapshot.source_sequences.get(event.source_id, -1)
            if event.sequence <= current_sequence:
                return {"applied": False, "snapshot": self.model.snapshot}
            # Persist first; if the durable append fails, in-memory state is unchanged.
            if not self.store.append(event):
                return {"applied": False, "snapshot": self.model.snapshot}
            snapshot, applied = self.model.apply(event)
            if not applied:
                raise RuntimeError("world model rejected an event accepted by the durable store")
            return {"applied": True, "snapshot": snapshot}

    def predict(self, *, now: float, horizon_seconds: float):
        return self.predictor.predict(
            self.model.snapshot, now=now, horizon_seconds=horizon_seconds
        )

    def close(self) -> None:
        self.store.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
