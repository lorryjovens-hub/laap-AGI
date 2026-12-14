import tempfile
import unittest
from pathlib import Path

from laap.nexus_runtime import SQLiteTrajectoryStore, UnifiedNexusRuntime
from laap.realtime_cognition import DecisionContext, ObservationEvent
from laap.world_model import PersistentWorldModelRuntime


class TestNexusRuntimeIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.world = PersistentWorldModelRuntime(root / "world.sqlite")
        self.trajectory = SQLiteTrajectoryStore(root / "trajectory.sqlite")
        self.runtime = UnifiedNexusRuntime(
            world=self.world, trajectory_store=self.trajectory
        )
        self.context = DecisionContext(
            goal_id="goal:operator-awareness",
            goal="keep the operator informed",
        )

    def tearDown(self):
        self.trajectory.close()
        self.world.close()
        self.temp.cleanup()

    def event(self, event_id="obs-1", sequence=1, timestamp=10.0, events=()):
        return ObservationEvent(
            event_id=event_id,
            source_id="camera:front",
            modality="video",
            observed_at=timestamp,
            sequence=sequence,
            entities={"person:1": {"position": [0.0, 0.0]}},
            events=tuple(events),
            confidence=0.95,
            artifact_refs=("artifact:frame-1",),
        )

    def test_cycle_uses_persistent_world_as_single_source_of_truth(self):
        result = self.runtime.cycle(
            self.event(), self.context, now=10.2, prediction_horizon_seconds=1.0,
            trajectory_id="life:one/task:one",
        )
        self.assertTrue(result.observation_applied)
        self.assertEqual(result.world_snapshot.version, 1)
        self.assertEqual(result.decision.state_version, 1)
        self.assertEqual(len(result.trajectory_records), 4)
        self.assertEqual(
            [r.stage.value for r in result.trajectory_records],
            ["observation", "world_state", "prediction", "decision"],
        )

    def test_hazard_proposal_is_recorded_but_never_executed(self):
        result = self.runtime.cycle(
            self.event(events=({
                "type": "hazard_detected", "risk": 0.8,
                "confidence": 0.99, "target": "vehicle:2",
            },)),
            self.context, now=10.2, trajectory_id="life:one/task:hazard",
        )
        self.assertEqual(result.decision.status, "proposed")
        decision_record = result.trajectory_records[-1]
        self.assertFalse(decision_record.provenance["execution_performed"])
        self.assertFalse(decision_record.provenance["authorization_granted"])

    def test_duplicate_observation_does_not_advance_world(self):
        first = self.runtime.cycle(
            self.event(), self.context, now=10.2, trajectory_id="life:one/task:first"
        )
        duplicate = self.runtime.cycle(
            self.event(), self.context, now=10.3, trajectory_id="life:one/task:duplicate"
        )
        self.assertTrue(first.observation_applied)
        self.assertFalse(duplicate.observation_applied)
        self.assertEqual(duplicate.world_snapshot.version, 1)
        self.assertEqual(duplicate.decision.status, "defer")
        self.assertIsNone(duplicate.decision.intent)

    def test_trajectory_is_durable_and_hash_chain_verifies(self):
        self.runtime.cycle(
            self.event(), self.context, now=10.2,
            trajectory_id="life:one/task:durable",
        )
        records = self.trajectory.list_records("life:one/task:durable")
        self.assertEqual(len(records), 3)
        self.assertTrue(self.trajectory.verify_chain("life:one/task:durable"))
        self.assertIsNone(records[0].previous_digest)
        self.assertEqual(records[1].previous_digest, records[0].digest)

    def test_invalid_time_is_rejected_before_world_mutation(self):
        with self.assertRaises(ValueError):
            self.runtime.cycle(self.event(), self.context, now=9.0)
        self.assertEqual(self.world.model.snapshot.version, 0)

    def test_invalid_prediction_horizon_is_rejected_before_world_mutation(self):
        with self.assertRaises(ValueError):
            self.runtime.cycle(
                self.event(), self.context, now=10.2,
                prediction_horizon_seconds=10_000.0,
            )
        self.assertEqual(self.world.model.snapshot.version, 0)

    def test_trace_stores_event_labels_not_unbounded_payloads(self):
        result = self.runtime.cycle(
            self.event(events=({
                "type": "hazard_detected",
                "payload": "do not persist arbitrary raw content",
            },)),
            self.context, now=10.2, trajectory_id="life:one/task:minimal",
        )
        observation_record = result.trajectory_records[0]
        self.assertEqual(observation_record.payload["event_types"], ["hazard_detected"])
        self.assertNotIn("payload", observation_record.payload)


if __name__ == "__main__":
    unittest.main()
