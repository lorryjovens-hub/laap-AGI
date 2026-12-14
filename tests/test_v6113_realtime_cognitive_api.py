import pytest
from aiohttp.test_utils import TestClient, TestServer

from laap_brain.api import create_app
from laap.world_model.runtime import PersistentWorldModelRuntime
from laap.realtime_cognition.policy import DecisionPolicy
from laap.nexus_runtime import UnifiedNexusRuntime, SQLiteTrajectoryStore


def make_runtime(tmp_path):
    world = PersistentWorldModelRuntime(tmp_path / "world.sqlite3")
    trajectory = SQLiteTrajectoryStore(tmp_path / "trajectory.sqlite3")
    return UnifiedNexusRuntime(
        world=world,
        policy=DecisionPolicy(),
        trajectory_store=trajectory,
    )


@pytest.mark.asyncio
async def test_duplex_stream_runs_nexus_and_emits_world_and_decision(tmp_path):
    runtime = make_runtime(tmp_path)
    client = TestClient(TestServer(create_app(nexus_runtime=runtime)))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        await ws.receive_json(timeout=2)
        await ws.send_json({
            "event": "input",
            "modality": "camera",
            "sequence": 1,
            "timestamp_ms": 1_800_000_000_000,
            "payload": {
                "entities": [{"entity_id": "object:1", "label": "cup"}],
                "relations": [],
                "events": [{"type": "object_detected"}],
                "confidence": 0.95,
            },
            "metadata": {"semantic": True},
        })
        scheduled = await ws.receive_json(timeout=2)
        state = await ws.receive_json(timeout=2)
        decision = await ws.receive_json(timeout=2)
        assert scheduled["event"] == "input.scheduled"
        assert state["event"] == "cognitive.state"
        assert state["payload"]["world"]["entities"]["object:1"]["attributes"]["label"] == "cup"
        assert decision["event"] == "decision.proposed"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_duplex_requires_transcript_not_raw_microphone_payload():
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        await ws.receive_json(timeout=2)
        await ws.send_json({
            "event": "input",
            "modality": "microphone",
            "sequence": 1,
            "payload": {"audio_base64": "AAAA"},
            "metadata": {"semantic": True},
        })
        response = await ws.receive_json(timeout=2)
        assert response["event"] == "error"
        assert response["payload"]["code"] == "transcript_required_raw_audio_not_allowed"
    finally:
        await client.close()
