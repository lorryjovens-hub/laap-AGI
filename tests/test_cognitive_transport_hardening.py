"""Dependency-light regression tests of the two existing cognitive buses."""
import importlib.util
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sync = load("_test_sync_bus", "laap/agi/cognitive_bus_sync.py")
# Isolate the router from optional Hermes integration and config side effects.
config = types.ModuleType("laap_brain.config")
config.STATE_DIR = Path(".")
with patch.dict(sys.modules, {"laap_brain.config": config}):
    router = load("_test_output_bus", "aris_brain/cognitive_bus.py")


class FragmentedSocket:
    def __init__(self, data):
        self.data = bytearray(data)
        self.closed = False

    def settimeout(self, timeout):
        if timeout <= 0:
            raise AssertionError("invalid timeout")

    def recv(self, size):
        size = min(size, 2, len(self.data))
        part = bytes(self.data[:size])
        del self.data[:size]
        return part

    def close(self):
        self.closed = True


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.node = sync.CognitiveBusSyncNode("local", pre_shared_key="test-only")
        self.received = []
        self.node._route_message = self.received.append

    def frame(self, payload):
        return len(payload).to_bytes(4, "big") + self.node._sign(payload) + payload

    def test_fragmented_header_signature_and_payload(self):
        payload = sync.SyncMessage(
            sync.SyncMessageType.HEARTBEAT, "peer", "peer", {}
        ).to_json().encode()
        conn = FragmentedSocket(self.frame(payload))
        self.node._handle_connection(conn, ("127.0.0.1", 1234))
        self.assertEqual(len(self.received), 1)
        self.assertTrue(conn.closed)

    def test_truncated_and_oversized_frames_rejected(self):
        for data in (b"\x00", (sync.MAX_SYNC_PAYLOAD_BYTES + 1).to_bytes(4, "big"),
                     self.frame(b'{"test":1}')[:-1]):
            conn = FragmentedSocket(data)
            self.node._handle_connection(conn, ("127.0.0.1", 1234))
            self.assertTrue(conn.closed)
        self.assertEqual(self.received, [])

    def test_invalid_signature_rejected(self):
        payload = b'{"test":1}'
        conn = FragmentedSocket(len(payload).to_bytes(4, "big") + b"x" * 32 + payload)
        self.node._handle_connection(conn, ("127.0.0.1", 1234))
        self.assertEqual(self.received, [])

    def test_ephemeral_secret_not_logged(self):
        with patch.dict(sync.os.environ, {}, clear=True):
            with patch.object(sync.secrets, "token_hex", return_value="SECRET_TEST_MARKER"):
                with self.assertLogs(sync.logger, level="WARNING") as logs:
                    sync.CognitiveBusSyncNode("test")
        self.assertNotIn("SECRET_TEST_MARKER", " ".join(logs.output))

    def test_read_deadline(self):
        with self.assertRaises(TimeoutError):
            sync._recv_exact(FragmentedSocket(b"abc"), 3, time.monotonic() - 1)


class RouterTests(unittest.TestCase):
    def test_stale_response_never_injected(self):
        with tempfile.TemporaryDirectory() as root:
            bus = router.CognitiveBus(root, max_poll_attempts=1)
            bus.state_file.write_text(json.dumps({
                "psi_cycle": 7, "quantum_engine": "qre_test", "quantum_response": "old"
            }))
            result = bus.route("new")
            self.assertEqual(result["decision"], "no_engine")
            self.assertFalse(result["use_engine_output"])
            self.assertEqual(result["response"], "")

    def test_poll_accepts_strictly_new_cycle(self):
        with tempfile.TemporaryDirectory() as root:
            bus = router.CognitiveBus(root, max_poll_attempts=2)
            old = {"psi_cycle": 3, "quantum_engine": "qre_test"}
            new = {"psi_cycle": 4, "quantum_engine": "qre_test"}
            with patch.object(bus, "read_psi_state", side_effect=[old, new]):
                self.assertEqual(bus.poll_for_response(3, 100), new)

    def test_atomic_input_failure_preserves_previous(self):
        with tempfile.TemporaryDirectory() as root:
            bus = router.CognitiveBus(root)
            self.assertTrue(bus.send_to_psi_core("original"))
            with patch.object(router.os, "replace", side_effect=OSError("blocked")):
                self.assertFalse(bus.send_to_psi_core("new"))
            self.assertEqual(json.loads(bus.input_queue.read_text())["text"], "original")
            self.assertEqual(list(Path(root).glob(".input-*.tmp")), [])

    def test_instance_output_isolation(self):
        with tempfile.TemporaryDirectory() as root:
            bus = router.CognitiveBus(root)
            (Path(root) / "agi_output.json").write_text(json.dumps({
                "timestamp": time.time(),
                "causal": [{"type": "need_analysis", "note": "instance-only"}],
            }))
            self.assertIn("instance-only", bus._read_agi_output())


if __name__ == "__main__":
    unittest.main()
