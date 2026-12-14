import unittest

from laap.realtime_cognition import (
    DecisionContext, DecisionPolicy, DecisionPolicyConfig,
    ObservationEvent, RealtimeCognitiveRuntime, TemporalWorldState,
)


class TestRealtimeCognitiveFabric(unittest.TestCase):
    def setUp(self):
        self.runtime = RealtimeCognitiveRuntime(
            state=TemporalWorldState(max_recent_events=8),
            policy=DecisionPolicy(DecisionPolicyConfig(max_state_age_seconds=3.0)),
        )
        self.context = DecisionContext(
            goal_id="goal:safety", goal="keep the operator informed",
            allowed_action_types=("notify", "observe", "ask_user"),
        )

    def event(self, *, event_id="e1", sequence=1, observed_at=10.0, events=()):
        return ObservationEvent(
            event_id=event_id, source_id="camera:front", modality="video",
            observed_at=observed_at, sequence=sequence,
            entities={"person:1": {"position": [1, 2]}},
            events=tuple(events), confidence=0.95,
        )

    def test_observation_updates_world_state(self):
        result = self.runtime.observe(self.event())
        self.assertTrue(result["applied"])
        self.assertEqual(result["state"].version, 1)
        self.assertIn("person:1", result["state"].entities)

    def test_duplicate_and_out_of_order_events_are_ignored(self):
        self.assertTrue(self.runtime.observe(self.event()).get("applied"))
        self.assertFalse(self.runtime.observe(self.event()).get("applied"))
        self.assertFalse(self.runtime.observe(self.event(
            event_id="old", sequence=1, observed_at=9.0
        )).get("applied"))
        self.assertEqual(self.runtime.state.snapshot.version, 1)

    def test_hazard_generates_proposal_not_execution(self):
        self.runtime.observe(self.event(events=({
            "type": "hazard_detected", "risk": 0.8,
            "confidence": 0.99, "target": "vehicle:2",
        },)))
        result = self.runtime.decide(self.context, now=10.5)
        self.assertEqual(result.status, "proposed")
        self.assertEqual(result.intent.action_type, "notify")
        self.assertTrue(result.intent.requires_confirmation)

    def test_stale_state_defers_decision(self):
        self.runtime.observe(self.event())
        result = self.runtime.decide(self.context, now=20.0)
        self.assertEqual(result.status, "defer")
        self.assertIn("world_state_stale", result.reasons)

    def test_disallowed_action_is_blocked(self):
        self.runtime.observe(self.event(events=({
            "type": "hazard_detected", "risk": 0.9, "confidence": 0.99,
        },)))
        context = DecisionContext(
            goal_id="g", goal="observe only", allowed_action_types=("observe",)
        )
        result = self.runtime.decide(context, now=10.1)
        self.assertEqual(result.status, "blocked")

    def test_invalid_confidence_rejected(self):
        with self.assertRaises(ValueError):
            self.runtime.observe(self.event(). __class__(
                event_id="bad", source_id="cam", modality="video",
                observed_at=1, sequence=1, confidence=1.2
            ))


if __name__ == "__main__":
    unittest.main()
