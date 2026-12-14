import unittest
from dataclasses import replace

from laap.contracts import ContractError, build_default_registry
from laap.multimodal_runtime.intelligence import RealtimeMediaIntelligence
from laap.multimodal_runtime.perception import PerceptionFrame, PerceptionModality
from laap.realtime_cognition.models import DecisionContext


class FakeNexus:
    def __init__(self):
        self.calls = []

    def cycle(self, event, context, **kwargs):
        self.calls.append((event, context, kwargs))
        return {"status": "accepted", "event_id": event.event_id}


def frame(timestamp=10.0, *, source="camera:front", confidence=0.9,
          content=None, metadata=None):
    return PerceptionFrame(
        modality=PerceptionModality.VISION,
        content=content if content is not None else {
            "entities": [{"entity_id": "person:1", "position": [1.0, 2.0]}],
            "relations": [{"subject": "person:1", "predicate": "near", "object": "door:1"}],
            "events": [{"type": "person_detected"}],
        },
        timestamp=timestamp,
        source=source,
        confidence=confidence,
        metadata=metadata or {},
    )


class TestRealtimeMediaIntelligence(unittest.TestCase):
    def test_semantic_media_batch_becomes_canonical_event(self):
        nexus = FakeNexus()
        runtime = RealtimeMediaIntelligence(nexus=nexus)
        context = DecisionContext(goal_id="g1", goal="maintain situational awareness")
        result = runtime.process(
            session_id="session-1",
            frames=[
                frame(10.0, metadata={"artifact_ref": "artifact:frame:1"}),
                frame(10.2, source="microphone:front", confidence=0.8,
                      content={"entities": [], "relations": [],
                               "events": [{"type": "speech_activity"}]}),
            ],
            now=10.3,
            context=context,
        )
        self.assertEqual(result.sequence, 0)
        self.assertEqual(result.envelope.event_type, "laap.observation.accepted")
        self.assertEqual(result.envelope.payload["source_id"], "media-session:session-1")
        self.assertEqual(result.envelope.payload["artifact_refs"], ["artifact:frame:1"])
        self.assertEqual(result.envelope.payload["events"], [
            {"type": "person_detected"}, {"type": "speech_activity"}
        ])
        self.assertEqual(len(nexus.calls), 1)
        self.assertEqual(result.cognitive_result["status"], "accepted")

    def test_raw_media_payload_is_not_forwarded_or_retained(self):
        runtime = RealtimeMediaIntelligence()
        raw = b"private-audio-or-video-bytes"
        result = runtime.process(
            session_id="session-raw",
            frames=[frame(content=raw, metadata={"artifact_ref": "artifact:raw:1"})],
            now=10.1,
        )
        serialized = result.envelope.canonical_bytes()
        self.assertNotIn(raw, serialized)
        self.assertNotIn(b"private-audio-or-video-bytes", serialized)
        self.assertIsInstance(result.fused_observation.frames[0].content, dict)
        self.assertEqual(result.fused_observation.frames[0].content["entities"], [])

    def test_nested_raw_media_fields_are_removed_from_semantic_entities(self):
        runtime = RealtimeMediaIntelligence()
        result = runtime.process(
            session_id="session-nested-raw",
            frames=[frame(content={
                "entities": [{"entity_id": "person:1", "position": [1, 2],
                             "raw_frame_bytes": "DO_NOT_FORWARD",
                             "feature_blob": b"private"}],
                "relations": [], "events": [],
            })],
            now=10.1,
        )
        payload = result.envelope.canonical_bytes().decode()
        self.assertNotIn("DO_NOT_FORWARD", payload)
        self.assertNotIn("feature_blob", payload)
        self.assertIn("person:1", payload)
    def test_rejects_excessive_temporal_skew_without_consuming_sequence(self):
        runtime = RealtimeMediaIntelligence(max_skew_seconds=0.25)
        with self.assertRaises(ValueError):
            runtime.process(
                session_id="session-skew",
                frames=[frame(10.0), frame(10.5)],
                now=10.6,
            )
        accepted = runtime.process(
            session_id="session-skew", frames=[frame(10.0)], now=10.1
        )
        self.assertEqual(accepted.sequence, 0)

    def test_rejects_out_of_order_explicit_sequence(self):
        runtime = RealtimeMediaIntelligence()
        runtime.process(session_id="session-seq", frames=[frame()], now=10.1, sequence=4)
        with self.assertRaises(ValueError):
            runtime.process(session_id="session-seq", frames=[frame(10.2)],
                            now=10.3, sequence=4)

    def test_rejects_invalid_confidence_and_non_finite_time(self):
        runtime = RealtimeMediaIntelligence()
        with self.assertRaises(ValueError):
            runtime.process(session_id="bad-confidence",
                            frames=[frame(confidence=float("nan"))], now=10.1)
        with self.assertRaises(ValueError):
            runtime.process(session_id="bad-time",
                            frames=[frame(timestamp=float("inf"))], now=10.1)

    def test_default_contract_rejects_unknown_payload_fields(self):
        runtime = RealtimeMediaIntelligence()
        result = runtime.process(
            session_id="session-contract", frames=[frame()], now=10.1
        )
        payload = dict(result.envelope.payload)
        payload["unreviewed_field"] = "must reject"
        with self.assertRaises(ContractError):
            build_default_registry().validate(replace(result.envelope, payload=payload))

    def test_enforces_frame_batch_bound(self):
        runtime = RealtimeMediaIntelligence(max_frames=1)
        with self.assertRaises(ValueError):
            runtime.process(session_id="too-many",
                            frames=[frame(10.0), frame(10.1)], now=10.2)


if __name__ == "__main__":
    unittest.main()
