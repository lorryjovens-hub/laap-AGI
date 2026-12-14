from __future__ import annotations

from pathlib import Path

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
        for event in self.store.load_events():
            self.model.apply(event)

    def observe(self, event: ObservationEvent) -> dict:
        # Persist first. A rejected duplicate/out-of-order event is not applied.
        if not self.store.append(event):
            return {"applied": False, "snapshot": self.model.snapshot}
        snapshot, applied = self.model.apply(event)
        return {"applied": applied, "snapshot": snapshot}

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
