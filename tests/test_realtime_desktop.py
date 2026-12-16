import asyncio
import json
import time
import unittest

from laap.agi.realtime_desktop import (
    DesktopSession, Scratchpad, TEXT_CAP, MARK_CAP, CaptureSampler,
    capture_region, demo_gateway, surface_capability,
)
from laap.agi.realtime_fabric import Journal, Runtime
from laap.agi.realtime_media import (
    Mailbox, CognitiveScheduler, Modality, MediaEvent, CognitionContext, Publish,
)
from laap.agi.realtime_gateway import Gateway, Proposal, Result


class DesktopTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.journal = Journal(":memory:")
        self.surface = Scratchpad()
        self.runtime = Runtime(self.journal)
        self.box = Mailbox("desk")
        self.scheduler = CognitiveScheduler(self.box)
        self.desktop = DesktopSession(self.surface, self.runtime, self.box, self.scheduler)
        self.gateway = demo_gateway("desk")

    async def asyncTearDown(self):
        self.desktop.close()
        self.journal.close()

    async def propose(self, intent="text:hello"):
        self.assertEqual(self.desktop.submit(intent), Publish.ACCEPTED)
        event = await self.box.get()
        context = CognitionContext(self.scheduler.generation, time.monotonic()+1)
        result = await self.gateway.handle(event, context)
        self.desktop.accept(event, context, result)
        return event, context, result

    async def test_real_bridge_requires_review_then_executes_once(self):
        await self.propose()
        review = self.desktop.review
        self.assertIsNotNone(review)
        self.assertEqual(self.surface.snapshot().text, "")
        self.assertEqual(self.runtime.grants, {})
        self.assertEqual((await self.desktop.approve("wrong")).status, "denied")
        receipt = await self.desktop.approve(review.token)
        self.assertEqual(receipt.status, "verified")
        self.assertEqual(self.surface.snapshot().text, "hello")
        self.assertEqual(self.runtime.grants, {})
        self.assertEqual((await self.desktop.approve(review.token)).status, "denied")

    async def test_user_edit_invalidates_review(self):
        await self.propose()
        token = self.desktop.review.token
        self.surface.set_user_value(TEXT_CAP, "manual")
        self.assertEqual((await self.desktop.approve(token)).status, "denied")
        self.assertEqual(self.surface.snapshot().text, "manual")

    async def test_aba_edit_invalidates_review(self):
        await self.propose()
        token = self.desktop.review.token
        self.surface.set_user_value(TEXT_CAP, "manual")
        self.surface.set_user_value(TEXT_CAP, "")
        self.assertEqual((await self.desktop.approve(token)).status, "denied")

    async def test_takeover_fences_review_and_requires_resume(self):
        await self.propose()
        token = self.desktop.review.token
        self.desktop.takeover()
        self.assertEqual((await self.desktop.approve(token)).status, "denied")
        with self.assertRaises(ValueError):
            self.desktop.submit("mark:on")
        self.desktop.resume()
        await self.propose("mark:on")
        self.assertEqual((await self.desktop.approve(self.desktop.review.token)).status, "verified")
        self.assertTrue(self.surface.snapshot().marked)

    async def test_result_replay_never_mints_second_review(self):
        event, context, result = await self.propose()
        token = self.desktop.review.token
        self.desktop.accept(event, context, result)
        self.assertEqual(self.desktop.review.token, token)
        await self.desktop.approve(token)
        self.desktop.accept(event, context, result)
        self.assertIsNone(self.desktop.review)

    async def test_new_intent_invalidates_old_review(self):
        await self.propose()
        token = self.desktop.review.token
        await self.propose("mark:on")
        self.assertEqual((await self.desktop.approve(token)).status, "denied")
        self.assertEqual((await self.desktop.approve(self.desktop.review.token)).status, "verified")

    async def test_mismatched_provenance_and_unauthorized_capabilities(self):
        self.desktop.submit("text:x")
        event = await self.box.get()
        context = CognitionContext(self.scheduler.generation, time.monotonic()+1)
        proposal = Proposal("proposal", "", "shell", '{"value":"bad"}')
        result = Result("other", event.source, event.sequence, context.generation, "fake", proposal, 1)
        self.desktop.accept(event, context, result)
        self.assertIsNone(self.desktop.review)
        result = Result("desk", event.source, event.sequence, context.generation, "fake", proposal, 1)
        self.desktop.accept(event, context, result)
        self.assertIsNone(self.desktop.review)

    async def test_no_model_grant_or_version_override(self):
        self.desktop.submit("text:x")
        event = await self.box.get()
        context = CognitionContext(self.scheduler.generation, time.monotonic()+1)
        proposal = Proposal("proposal", "", TEXT_CAP, '{"value":"x","version":"override"}')
        result = Result("desk", event.source, event.sequence, context.generation, "fake", proposal, 1)
        self.desktop.accept(event, context, result)
        self.assertIsNone(self.desktop.review)
        self.assertEqual(self.runtime.grants, {})

    async def test_vision_proposals_cannot_create_review(self):
        now = time.monotonic()
        event = MediaEvent("desk", "desktop-vision", Modality.VISION, 1, now, now, b"x", now+1)
        context = CognitionContext(self.scheduler.generation, now+1)
        result = Result("desk", event.source, event.sequence, context.generation, "fake",
                        Proposal("proposal", "", TEXT_CAP, '{"value":"x"}'), 1)
        self.desktop.accept(event, context, result)
        self.assertIsNone(self.desktop.review)

    async def test_expired_review(self):
        self.desktop.review_seconds = .001
        await self.propose()
        token = self.desktop.review.token
        await asyncio.sleep(.02)
        self.assertEqual((await self.desktop.approve(token)).status, "denied")

    async def test_cas_rejects_stale_version(self):
        cap = surface_capability(self.surface, TEXT_CAP)
        version = self.surface.snapshot().version
        self.surface.set_user_value(TEXT_CAP, "user")
        with self.assertRaises(RuntimeError):
            await cap.execute({"version": version, "value": "model"})
        self.assertEqual(self.surface.snapshot().text, "user")

    async def test_full_scheduler_integration(self):
        done = asyncio.Event()
        def sink(event, context, result):
            self.desktop.accept(event, context, result)
            done.set()
        task = asyncio.create_task(self.scheduler.serve(self.gateway.handle, sink))
        try:
            self.desktop.submit("mark:on")
            await asyncio.wait_for(done.wait(), 1)
            self.assertFalse(self.surface.snapshot().marked)
            self.assertEqual((await self.desktop.approve(self.desktop.review.token)).status, "verified")
            self.assertTrue(self.surface.snapshot().marked)
        finally:
            self.desktop.close()
            await asyncio.wait_for(task, 1)


class FakeImage:
    size = (20, 10)
    def convert(self, mode):
        return self
    def save(self, buf, format):
        buf.write(b"\x89PNG\r\n\x1a\nfake")


class CaptureTests(unittest.TestCase):
    def test_geometry_checked_and_no_full_screen(self):
        calls = []
        def grab(**kwargs):
            calls.append(kwargs)
            return FakeImage()
        shot = capture_region((2, 3, 22, 13), grab=grab, clock=lambda: 12)
        self.assertEqual(calls, [{"bbox": (2,3,22,13)}])
        self.assertEqual(shot.captured_at, 12)
        for region in ((0, 0, 3000, 10), (0,0,0,10), (0,0,21,10)):
            with self.assertRaises(ValueError):
                capture_region(region, grab=grab)

    def test_sampler_throttle_and_deduplication(self):
        now, calls = [10.], []
        def grab(**kwargs):
            calls.append(kwargs)
            return FakeImage()
        sampler = CaptureSampler(.25)
        region = (0,0,20,10)
        self.assertIsNotNone(sampler.sample(region, grab=grab, clock=lambda: now[0]))
        self.assertIsNone(sampler.sample(region, grab=grab, clock=lambda: now[0]))
        self.assertEqual(len(calls), 1)
        now[0] += 1
        self.assertIsNone(sampler.sample(region, grab=grab, clock=lambda: now[0]))
        self.assertEqual(len(calls), 2)
        sampler.reset()
        self.assertIsNotNone(sampler.sample(region, grab=grab, clock=lambda: now[0]))
