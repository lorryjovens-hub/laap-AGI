import tempfile
import unittest
from pathlib import Path

from laap.realtime_cognition.models import ObservationEvent
from laap.world_model import (
    ConstantVelocityPredictor, PersistentWorldModelRuntime, TemporalWorldModel,
)


def event(event_id, seq, ts, entities, relations=(), events=()):
    return ObservationEvent(
        event_id=event_id, source_id="camera:front", modality="video",
        observed_at=ts, sequence=seq, entities=entities,
        relations=tuple(relations), events=tuple(events), confidence=0.95,
    )


class TestTemporalWorldModel(unittest.TestCase):
    def test_entity_lifecycle_velocity_and_prediction(self):
        model = TemporalWorldModel()
        model.apply(event("e1", 1, 1.0, {"person:1": {"position": [0, 0]}}))
        snapshot, applied = model.apply(event("e2", 2, 2.0, {"person:1": {"position": [2, 4]}}))
        self.assertTrue(applied)
        self.assertEqual(snapshot.entities["person:1"].velocity, (2.0, 4.0))
        prediction = ConstantVelocityPredictor().predict(snapshot, now=2.0, horizon_seconds=1.5)
        self.assertEqual(prediction[0].predicted_position, (5.0, 10.0))
        self.assertEqual(snapshot.transitions[0].change, "updated")

    def test_relations_are_upserted_by_triple(self):
        model = TemporalWorldModel()
        model.apply(event("e1", 1, 1.0, {"a": {}, "b": {}}, [
            {"subject": "a", "predicate": "near", "object": "b", "confidence": 0.8}
        ]))
        snapshot, _ = model.apply(event("e2", 2, 2.0, {}, [
            {"subject": "a", "predicate": "near", "object": "b", "confidence": 0.9}
        ]))
        self.assertEqual(len(snapshot.relations), 1)
        self.assertEqual(snapshot.relations[0].confidence, 0.9)

    def test_entity_removal_and_staleness(self):
        model = TemporalWorldModel(entity_stale_after_seconds=2.0)
        model.apply(event("e1", 1, 1.0, {"item": {"label": "cup"}}))
        snapshot, _ = model.apply(event("e2", 2, 5.0, {"other": {"label": "book"}}))
        self.assertTrue(snapshot.entities["item"].stale)
        removed, _ = model.apply(event("e3", 3, 6.0, {"item": {"lifecycle": "deleted"}}))
        self.assertNotIn("item", removed.entities)
        self.assertEqual(removed.transitions[0].change, "removed")

    def test_out_of_order_and_duplicate_events_do_not_mutate(self):
        model = TemporalWorldModel()
        model.apply(event("e1", 1, 1.0, {"x": {"v": 1}}))
        snapshot, applied = model.apply(event("e1", 1, 1.0, {"x": {"v": 9}}))
        self.assertFalse(applied)
        self.assertEqual(snapshot.entities["x"].attributes["v"], 1)
        snapshot, applied = model.apply(event("e-old", 1, 2.0, {"x": {"v": 9}}))
        self.assertFalse(applied)
        self.assertEqual(snapshot.version, 1)

    def test_sqlite_replay_and_idempotent_append(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "world.db"
            runtime = PersistentWorldModelRuntime(db)
            first = event("e1", 1, 1.0, {"robot": {"position": [1, 1]}})
            self.assertTrue(runtime.observe(first)["applied"])
            self.assertFalse(runtime.observe(first)["applied"])
            runtime.close()
            recovered = PersistentWorldModelRuntime(db)
            self.assertEqual(recovered.model.snapshot.version, 1)
            self.assertIn("robot", recovered.model.snapshot.entities)
            recovered.close()

    def test_persistent_runtime_rejects_stale_sequence_before_logging(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "world.db"
            runtime = PersistentWorldModelRuntime(db)
            self.assertTrue(runtime.observe(event("e1", 2, 2.0, {"x": {"v": 2}}))["applied"])
            self.assertFalse(runtime.observe(event("late", 1, 3.0, {"x": {"v": 1}}))["applied"])
            runtime.close()
            recovered = PersistentWorldModelRuntime(db)
            self.assertEqual(recovered.model.snapshot.version, 1)
            self.assertEqual(recovered.model.snapshot.entities["x"].attributes["v"], 2)
            recovered.close()

    def test_replay_preserves_ingestion_order_across_clock_skew(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "world.db"
            runtime = PersistentWorldModelRuntime(db)
            runtime.observe(event("e1", 1, 20.0, {"x": {"v": 1}}))
            runtime.observe(event("e2", 2, 10.0, {"x": {"v": 2}}))
            runtime.close()
            recovered = PersistentWorldModelRuntime(db)
            self.assertEqual(recovered.model.snapshot.entities["x"].attributes["v"], 2)
            self.assertEqual(recovered.model.snapshot.source_sequences["camera:front"], 2)
            recovered.close()

    def test_prediction_horizon_is_bounded(self):
        model = TemporalWorldModel()
        model.apply(event("e1", 1, 1.0, {"x": {"position": [0]}}))
        with self.assertRaises(ValueError):
            ConstantVelocityPredictor(max_horizon_seconds=2).predict(
                model.snapshot, now=1.0, horizon_seconds=3.0
            )


if __name__ == "__main__":
    unittest.main()
