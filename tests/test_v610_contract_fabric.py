import unittest

from laap.contracts import (
    ContractError, ContractRegistry, EventContract, EventEnvelope,
    observation_event_to_envelope,
)
from laap.realtime_cognition import ObservationEvent


def validate_v1(payload):
    required = {"source_id", "modality", "sequence", "entities", "relations",
                "events", "confidence", "artifact_refs"}
    missing = required - set(payload)
    if missing:
        raise ContractError(f"missing observation payload fields: {sorted(missing)}")


class TestCanonicalContractFabric(unittest.TestCase):
    def setUp(self):
        self.registry = ContractRegistry()
        self.registry.register(EventContract(
            "laap.observation.accepted", "1.0.0", validate_v1,
            "Normalized semantic observation",
        ))

    def event(self):
        return ObservationEvent(
            event_id="obs:1", source_id="camera:front", modality="video",
            observed_at=10.0, sequence=1,
            entities={"person:1": {"position": [1.0, 2.0]}},
            events=({"type": "person_detected"},), confidence=0.9,
            artifact_refs=("artifact:frame:1",),
        )

    def test_observation_adapter_emits_valid_canonical_envelope(self):
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1,
            trace_id="trace:1", subject_id="life:1",
        )
        self.registry.validate(envelope)
        self.assertEqual(envelope.event_type, "laap.observation.accepted")
        self.assertEqual(envelope.payload["source_id"], "camera:front")
        self.assertEqual(envelope.payload["artifact_refs"], ["artifact:frame:1"])
        self.assertNotIn("raw_frame_bytes", envelope.canonical_bytes().decode())

    def test_canonical_round_trip_has_stable_digest(self):
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1
        )
        restored = EventEnvelope.from_dict(envelope.to_dict())
        self.assertEqual(envelope.digest, restored.digest)
        self.assertEqual(envelope.canonical_bytes(), restored.canonical_bytes())

    def test_rejects_unknown_envelope_fields(self):
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1
        )
        data = envelope.to_dict()
        data["surprise"] = True
        with self.assertRaises(ContractError):
            EventEnvelope.from_dict(data)

    def test_rejects_non_finite_timestamps(self):
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1
        )
        data = envelope.to_dict()
        data["emitted_at"] = float("nan")
        with self.assertRaises(ContractError):
            EventEnvelope.from_dict(data)

    def test_rejects_unregistered_versions_without_implicit_fallback(self):
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1
        )
        from dataclasses import replace
        newer = replace(envelope, schema_version="2.0.0")
        with self.assertRaises(ContractError):
            self.registry.validate(newer)

    def test_requires_explicit_upcaster_for_version_transition(self):
        self.registry.register(EventContract(
            "laap.observation.accepted", "1.1.0",
            lambda payload: validate_v1(payload),
            "Observation payload with additive metadata",
        ))
        envelope = observation_event_to_envelope(
            self.event(), correlation_id="cycle:1", emitted_at=10.1
        )
        with self.assertRaises(ContractError):
            self.registry.normalize(envelope, target_version="1.1.0")
        self.registry.register_upcaster(
            "laap.observation.accepted", "1.0.0", "1.1.0",
            lambda payload: {**payload, "normalization_revision": 1},
        )
        upgraded = self.registry.normalize(envelope, target_version="1.1.0")
        self.assertEqual(upgraded.schema_version, "1.1.0")
        self.assertEqual(upgraded.payload["normalization_revision"], 1)
        self.registry.validate(upgraded)

    def test_enforces_payload_size_limit(self):
        envelope = EventEnvelope(
            event_id="e:1", event_type="laap.test.event", schema_version="1.0.0",
            occurred_at=1.0, emitted_at=1.1, producer="test",
            correlation_id="c:1", payload={"blob": "x" * 1024},
        )
        with self.assertRaises(ContractError):
            envelope.validate(max_payload_bytes=128)


if __name__ == "__main__":
    unittest.main()
