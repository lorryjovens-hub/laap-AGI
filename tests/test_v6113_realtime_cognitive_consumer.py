import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from laap.multimodal_runtime.cognitive_consumer import RealtimeCognitiveConsumer


def _runtime():
    runtime = Mock()
    snapshot = SimpleNamespace(
        version=3,
        updated_at=100.0,
        confidence=0.9,
        entities={
            "person:1": SimpleNamespace(
                attributes={"label": "person"},
                first_seen_at=90.0,
                last_seen_at=100.0,
                observation_count=2,
                velocity=None,
                stale=False,
            )
        },
        relations=(),
        transitions=(),
    )
    decision = SimpleNamespace(intent=None, status="defer")
    cycle = SimpleNamespace(
        world_snapshot=snapshot,
        observation_applied=True,
        decision=decision,
    )
    runtime.cycle.return_value = cycle
    runtime._decision_payload.return_value = {"status": "defer", "intent": None}
    return runtime


def test_text_input_enters_canonical_nexus_cycle_and_returns_projection():
    runtime = _runtime()
    consumer = RealtimeCognitiveConsumer(runtime)
    encoded = json.dumps({"payload": "hello nexus", "metadata": {}}).encode()

    result = consumer.consume(
        session_id="session:test",
        sequence=1,
        modality="text",
        encoded=encoded,
    )

    assert result.accepted is True
    assert result.world_version == 3
    assert result.observation_applied is True
    assert result.world["entities"]["person:1"]["attributes"]["label"] == "person"
    assert result.decision["status"] == "defer"
    event, context = runtime.cycle.call_args.args
    assert event.events[0]["text"] == "hello nexus"
    assert context.allowed_action_types == ("observe", "notify", "ask_user")


def test_semantic_camera_projection_becomes_observation_entities():
    runtime = _runtime()
    consumer = RealtimeCognitiveConsumer(runtime)
    encoded = json.dumps({
        "payload": {
            "entities": [{"entity_id": "object:1", "label": "cup"}],
            "relations": [],
            "events": [{"type": "object_detected"}],
            "confidence": 0.95,
        },
        "metadata": {"semantic": True},
    }).encode()

    result = consumer.consume(
        session_id="session:test",
        sequence=2,
        modality="camera",
        encoded=encoded,
    )

    event = runtime.cycle.call_args.args[0]
    assert event.entities["object:1"]["label"] == "cup"
    assert event.events[0]["type"] == "object_detected"
    assert result.world_version == 3


@pytest.mark.parametrize("payload", [
    {"payload": {"text": "x" * 9000}, "metadata": {}},
    {"payload": {"text": "hello", "confidence": 1.5}, "metadata": {}},
])
def test_consumer_rejects_invalid_or_unbounded_semantics(payload):
    consumer = RealtimeCognitiveConsumer(_runtime())
    with pytest.raises(ValueError):
        consumer.consume(
            session_id="session:test",
            sequence=1,
            modality="text",
            encoded=json.dumps(payload).encode(),
        )
