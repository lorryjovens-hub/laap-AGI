import json

import pytest
from aiohttp.test_utils import TestClient, TestServer

from laap_brain.api import create_app


@pytest.mark.asyncio
async def test_duplex_websocket_accepts_and_schedules_semantic_input():
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        welcome = await ws.receive_json(timeout=2)
        assert welcome["event"] == "session.start"
        await ws.send_json({
            "event": "input", "modality": "text", "sequence": 1,
            "payload": "hello nexus", "metadata": {"final": True},
        })
        scheduled = await ws.receive_json(timeout=2)
        assert scheduled["event"] == "input.scheduled"
        assert scheduled["payload"]["modality"] == "text"
        assert scheduled["payload"]["priority"] == "interactive"
        await ws.close()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_duplex_rejects_raw_camera_frames_on_semantic_socket():
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        await ws.receive_json(timeout=2)
        await ws.send_json({
            "event": "input", "modality": "camera", "sequence": 1,
            "payload": {"frame_bytes": "AAAA"},
            "metadata": {"semantic": True},
        })
        response = await ws.receive_json(timeout=2)
        assert response["event"] == "error"
        assert response["payload"]["code"] == "raw_media_not_allowed_on_semantic_duplex"
        await ws.close()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_duplex_interrupt_is_control_event():
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        await ws.receive_json(timeout=2)
        await ws.send_json({"event": "interrupt", "reason": "user"})
        response = await ws.receive_json(timeout=2)
        assert response["event"] == "interrupt"
        assert response["payload"]["reason"] == "user"
        await ws.close()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_duplex_accepts_allowlisted_semantic_camera_projection():
    client = TestClient(TestServer(create_app()))
    await client.start_server()
    try:
        ws = await client.ws_connect("/v1/duplex")
        await ws.receive_json(timeout=2)
        await ws.send_json({
            "event": "input", "modality": "camera", "sequence": 1,
            "payload": {
                "entities": [{"entity_id": "person:1", "label": "person"}],
                "relations": [], "events": [{"type": "person_detected"}],
                "artifact_ref": "artifact:camera:1",
            },
            "metadata": {"semantic": True},
        })
        response = await ws.receive_json(timeout=2)
        assert response["event"] == "input.scheduled"
        assert response["payload"]["modality"] == "camera"
    finally:
        await client.close()
