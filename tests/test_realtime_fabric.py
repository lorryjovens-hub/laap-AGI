import asyncio
from dataclasses import replace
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


    async def test_restart_fences_old_action_even_with_new_grant(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "journal.sqlite")
            first = Journal(path)
            rt = Runtime(first)
            rt.register_body("disk")
            rt.register("disk", "set", self.body.capability())
            rt.grant("disk", "set", 10)
            action = Action.from_frame(rt.observe("disk", 1, "v1"), "set", {"value": 5})
            first.close()
            second = Journal(path)
            try:
                restarted = Runtime(second)
                restarted.register_body("disk")
                self.assertGreater(restarted.epochs["disk"], action.epoch)
                restarted.register("disk", "set", self.body.capability())
                restarted.grant("disk", "set", 10)
                restarted.observe("disk", 1, "v1")
                self.assertEqual((await restarted.dispatch(action)).status, "denied")
                self.assertEqual(self.body.calls, 0)
            finally:
                second.close()

    async def test_recovery_requires_explicit_reconciliation(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "journal.sqlite")
            first = Journal(path)
            rt = Runtime(first)
            rt.register_body("disk")
            frame = rt.observe("disk", 1, "v1")
            action = Action.from_frame(frame, "set", {"value": 5})
            first.reserve(action)
            first.close()
            second = Journal(path)
            try:
                rt = Runtime(second)
                rt.register_body("disk")
                rt.register("disk", "set", self.body.capability())
                self.assertIn("disk", rt.paused)
                with self.assertRaises(ValueError):
                    rt.resume("disk")
                with self.assertRaises(ValueError):
                    rt.grant("disk", "set", 10)
                with self.assertRaises(ValueError):
                    rt.reconcile("disk", action.id, "", "no_effect_observed")
                rt.reconcile("disk", action.id, "inspection:123", "no_effect_observed")
                self.assertEqual(second.lookup(action.id).status, "reconciled")
                rt.resume("disk")
                rt.grant("disk", "set", 10)
                next_action = Action.from_frame(rt.observe("disk", 1, "v2"),
                                                "set", {"value": 9})
                self.assertEqual((await rt.dispatch(next_action)).status, "verified")
            finally:
                second.close()

    async def test_persistent_pause_survives_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "journal.sqlite")
            j = Journal(path)
            rt = Runtime(j)
            rt.register_body("disk")
            rt.takeover("disk")
            previous = rt.epochs["disk"]
            j.close()
            j = Journal(path)
            try:
                rt = Runtime(j)
                rt.register_body("disk")
                self.assertIn("disk", rt.paused)
                self.assertGreater(rt.epochs["disk"], previous)
            finally:
                j.close()

    async def test_resource_binding_and_live_probe(self):
        version = ["v1"]
        cap = replace(self.body.capability(), current_version=lambda: version[0])
        self.runtime.register("demo", "versioned", cap)
        self.runtime.grant("demo", "versioned", 10)
        frame = self.runtime.observe("demo", 1, "v1")
        action = Action.from_frame(frame, "versioned", {"value": 2})
        wrong = replace(action, state_ref="wrong")
        self.assertEqual((await self.runtime.dispatch(wrong)).detail, "resource version mismatch")
        version[0] = "v2"
        self.assertEqual((await self.runtime.dispatch(action)).detail, "live resource version mismatch")
        self.assertEqual(self.body.calls, 0)

    async def test_observation_consumed_after_action(self):
        self.runtime.grant("demo", "set", 10)
        frame = self.frame()
        self.assertEqual((await self.runtime.dispatch(self.action(frame))).status, "verified")
        self.assertEqual((await self.runtime.dispatch(self.action(frame))).status, "denied")
        self.assertEqual(self.body.calls, 1)
        with self.assertRaises(ValueError):
            self.frame(1)
        fresh = self.frame(2)
        self.assertEqual((await self.runtime.dispatch(self.action(fresh))).status, "verified")
        self.assertEqual(self.body.calls, 2)

    async def test_failed_verification_requires_reconciliation(self):
        async def execute(p):
            pass
        async def verify(p):
            return False
        self.runtime.register("demo", "fail", Capability(lambda p: True, execute, verify))
        self.runtime.grant("demo", "fail", 10)
        action = Action.from_frame(self.frame(), "fail", {})
        self.assertEqual((await self.runtime.dispatch(action)).status, "unknown")
        with self.assertRaises(ValueError):
            self.runtime.resume("demo")
        self.runtime.reconcile("demo", action.id, "manual:1", "effect_observed")
        self.runtime.resume("demo")
        self.assertNotIn("demo", self.runtime.paused)


if __name__ == "__main__":
    unittest.main()
