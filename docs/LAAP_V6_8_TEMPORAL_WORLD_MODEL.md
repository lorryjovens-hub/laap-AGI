# LAAP V6.8 — Temporal World Model

## Purpose

V6.8 turns V6.7's event-fed state boundary into a replayable temporal model.
It tracks entity lifecycle, explicit relations, observation freshness,
state transitions, and bounded short-horizon kinematic predictions.

## Data path

Media/perception adapters
→ V6.7 ObservationEvent
→ TemporalWorldModel
→ WorldModelSnapshot
→ ConstantVelocityPredictor
→ prediction + assumptions + uncertainty
→ V6.7 DecisionContext / policy integration (next integration phase)

## Components

- `EntityState`: attributes, first/last observation timestamps, observation
  count, optional estimated velocity, stale marker.
- `RelationState`: explicit subject-predicate-object facts with confidence.
- `EntityTransition`: created/updated/removed deltas for downstream consumers.
- `TemporalWorldModel`: thread-safe reducer, sequence/deduplication guards,
  bounded entity/relation/event collections, explicit lifecycle removal.
- `SQLiteObservationStore`: append-only event log, unique event and
  (source, sequence) constraints, WAL, full synchronous commits, deterministic
  event-time replay.
- `ConstantVelocityPredictor`: transparent bounded baseline with confidence
  decay and uncertainty growth.

## Semantics and limits

The predictor only extrapolates when two compatible position observations exist.
It is not a learned physical simulator, causal world model, or collision
avoidance system. Position units and coordinate frames are supplied by adapters;
the core does not silently assume meters or a shared coordinate system.

Relations are asserted by upstream perception/reasoning and are not inferred
from proximity without coordinate metadata. Persistence stores normalized
semantic observations, not raw audio/video. Raw media remains in the media
fabric and is referenced by opaque artifact IDs.

## Correctness and safety

- Duplicate event IDs and repeated/out-of-order source sequences are rejected.
- Event payload and relation confidence are validated before state mutation.
- State collections and prediction horizon are bounded.
- Persistence is append-only and idempotent.
- Predictions include their method, assumptions, confidence and uncertainty.
- Predictions are informational; they do not authorize physical or digital
  actions. Any action must pass through LAAP's separate authorization,
  sandbox, worker and audit boundaries.

## Validation

Focused tests cover velocity estimation, prediction, relation upsert, lifecycle
removal, stale entities, replay, duplicate suppression and horizon bounds.
Run with: `python -m pytest tests/test_v68_temporal_world_model.py`

## Next integration work

1. Feed V6.7 observation streams into this model without duplicating state stores.
2. Add event-time watermarks and multi-source clock normalization.
3. Add spatial coordinate-frame registry and explicit transforms.
4. Add learned dynamics models behind the predictor interface and evaluate
   against the constant-velocity baseline.
5. Persist decision traces and prediction outcomes for calibration.
