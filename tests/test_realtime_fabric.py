import asyncio
import tempfile
import unittest
from pathlib import Path

from laap.agi.realtime_fabric import Action, Capability, Journal, Runtime, SimulatedBody


class FabricTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.journal = Journal(":memory:")
        self.runtime = Runtime(self.journal)
        self.body = SimulatedBody()
        self.runtime.register_body("demo")
        self.runtime.register("demo", "set", self.body.capability())

    async def asyncTearDown(self):
        self.journal.close()

    def frame(self, seq=1):
        return self.runtime.observe("demo", seq, "sim")

    def action(self, frame, value=5):
        return Action.from_frame(frame, "set", {"value": value})

    async def test_denied_without_grant(self):
        result = await self.runtime.dispatch(self.action(self.frame()))
        self.assertEqual(result.status, "denied")
        self.assertEqual(self.body.calls, 0)

    async def test_verified_and_duplicate(self):
        self.runtime.grant("demo", "set", 10)
        action = self.action(self.frame())
        self.assertEqual((await self.runtime.dispatch(action)).status, "verified")
        self.assertEqual((await self.runtime.dispatch(action)).status, "duplicate")
        self.assertEqual(self.body.calls, 1)

    async def test_stale_and_schema(self):
        self.runtime.grant("demo", "set", 10)
        stale = self.frame()
        fresh = self.frame(2)
        self.assertEqual((await self.runtime.dispatch(self.action(stale))).status, "denied")
        self.assertEqual((await self.runtime.dispatch(self.action(fresh, 101))).status, "denied")
        self.assertEqual(self.body.calls, 0)

    async def test_takeover_fences(self):
        self.runtime.grant("demo", "set", 10)
        action = self.action(self.frame())
        self.runtime.takeover("demo")
        self.runtime.resume("demo")
        self.assertEqual((await self.runtime.dispatch(action)).status, "denied")
        self.assertEqual((await self.runtime.dispatch(self.action(self.frame(2)))).status, "denied")

    async def test_expired_observation(self):
        self.runtime.max_age = 0.001
        self.runtime.grant("demo", "set", 10)
        action = self.action(self.frame())
        await asyncio.sleep(0.02)
        self.assertEqual((await self.runtime.dispatch(action)).status, "denied")

    async def test_failed_verification_pauses_body(self):
        async def execute(p):
            pass
        async def verify(p):
            return False
        self.runtime.register("demo", "fail", Capability(lambda p: True, execute, verify))
        self.runtime.grant("demo", "fail", 10)
        action = Action.from_frame(self.frame(), "fail", {})
        self.assertEqual((await self.runtime.dispatch(action)).status, "unknown")
        self.assertIn("demo", self.runtime.paused)

    async def test_cancel_inflight(self):
        started = asyncio.Event()
        async def execute(p):
            started.set()
            await asyncio.sleep(60)
        async def verify(p):
            return True
        self.runtime.register("demo", "slow", Capability(lambda p: True, execute, verify))
        self.runtime.grant("demo", "slow", 10)
        action = Action.from_frame(self.frame(), "slow", {}, ttl=2)
        task = asyncio.create_task(self.runtime.dispatch(action))
        await started.wait()
        self.runtime.takeover("demo")
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.journal.lookup(action.id).status, "unknown")

    async def test_recovery_never_replays_pending(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "journal.sqlite")
            journal = Journal(path)
            action = self.action(self.frame())
            self.assertTrue(journal.reserve(action))
            journal.close()
            recovered = Journal(path)
            self.assertEqual(recovered.lookup(action.id).status, "unknown")
            self.assertFalse(recovered.reserve(action))
            recovered.close()


if __name__ == "__main__":
    unittest.main()
