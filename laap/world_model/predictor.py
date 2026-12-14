from __future__ import annotations

import math
from .types import EntityPrediction, WorldModelSnapshot


class ConstantVelocityPredictor:
    """Transparent short-horizon kinematic baseline, not a learned world model."""

    def __init__(self, *, max_horizon_seconds: float = 5.0,
                 confidence_decay_per_second: float = 0.18,
                 uncertainty_growth_per_second: float = 0.25):
        if max_horizon_seconds <= 0:
            raise ValueError("max_horizon_seconds must be positive")
        if confidence_decay_per_second < 0 or uncertainty_growth_per_second < 0:
            raise ValueError("decay and uncertainty rates must be non-negative")
        self.max_horizon_seconds = max_horizon_seconds
        self.confidence_decay_per_second = confidence_decay_per_second
        self.uncertainty_growth_per_second = uncertainty_growth_per_second

    def predict(self, snapshot: WorldModelSnapshot, *, now: float,
                horizon_seconds: float) -> tuple[EntityPrediction, ...]:
        if horizon_seconds <= 0 or horizon_seconds > self.max_horizon_seconds:
            raise ValueError("horizon_seconds outside configured prediction horizon")
        if now < snapshot.updated_at:
            raise ValueError("now cannot precede world model timestamp")
        results = []
        for entity_id, entity in snapshot.entities.items():
            raw_position = entity.attributes.get("position")
            position = self._vector(raw_position)
            velocity = entity.velocity
            predicted = None
            method = "state_only"
            assumptions = ["No learned dynamics; extrapolation is a local baseline."]
            if position is not None and velocity is not None and len(position) == len(velocity):
                predicted = tuple(p + v * horizon_seconds for p, v in zip(position, velocity))
                method = "constant_velocity"
                assumptions.append("Velocity estimated from the two latest valid position observations.")
            age = max(0.0, now - entity.last_seen_at)
            confidence = max(0.0, min(1.0, (1.0 - self.confidence_decay_per_second * (age + horizon_seconds))))
            uncertainty = (age + horizon_seconds) * self.uncertainty_growth_per_second
            if entity.stale:
                confidence *= 0.5
                assumptions.append("Entity is marked stale.")
            results.append(EntityPrediction(
                entity_id=entity_id, horizon_seconds=horizon_seconds,
                predicted_position=predicted, velocity=velocity,
                confidence=confidence, method=method,
                assumptions=tuple(assumptions), uncertainty_radius=uncertainty,
            ))
        return tuple(results)

    @staticmethod
    def _vector(value) -> tuple[float, ...] | None:
        if not isinstance(value, (list, tuple)) or not value:
            return None
        try:
            vector = tuple(float(x) for x in value)
        except (TypeError, ValueError):
            return None
        if not all(math.isfinite(x) for x in vector):
            return None
        return vector
