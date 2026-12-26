import asyncio
import unittest

from laap.agi.realtime_media import (
    Mailbox, MailboxClosed, Modality, Publish, StreamSpec, CognitiveScheduler,
)


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class MailboxTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.clock = Clock()
        self.box = Mailbox("desk", max_events=4, max_bytes=16, clock=self.clock)
        self.box.register("mic", StreamSpec(Modality.AUDIO, 2, 2, 8))
        self.box.register("screen", StreamSpec(Modality.VISION, 1, 1, 8))
        self.box.register("intent", StreamSpec(Modality.INTENT, 2, 5, 8))

    async def test_audio_backpressure_retry_order(self):
        self.assertEqual(self.box.publish("mic", 1, b"a"), Publish.ACCEPTED)
        self.assertEqual(self.box.publish("mic", 2, b"b"), Publish.ACCEPTED)
        self.assertEqual(self.box.publish("mic", 3, b"c"), Publish.BACKPRESSURE)
        self.assertEqual((await self.box.get()).sequence, 1)
        self.assertEqual(self.box.publish("mic", 3, b"c"), Publish.ACCEPTED)
        self.assertEqual((await self.box.get()).sequence, 2)
        self.assertEqual((await self.box.get()).sequence, 3)

    async def test_vision_latest_and_bytes(self):
        self.box.publish("screen", 1, b"old")
        self.assertEqual(self.box.publish("screen", 2, b"newest"), Publish.COALESCED)
        self.assertEqual(self.box.metrics()["queued_bytes"], 6)
        self.assertEqual((await self.box.get()).payload, b"newest")
        self.assertEqual(self.box.metrics()["queued_bytes"], 0)

    async def test_global_budget_replacement_atomic(self):
        self.box.publish("mic", 1, b"12345678")
        self.box.publish("intent", 1, b"1234")
        self.box.publish("screen", 1, b"1234")
        self.assertEqual(self.box.publish("screen", 2, b"12345678"), Publish.BACKPRESSURE)
        self.assertEqual(self.box.metrics()["queued_bytes"], 16)
        await self.box.get()
        self.assertEqual(self.box.publish("screen", 2, b"12345678"), Publish.COALESCED)

    async def test_round_robin(self):
        self.box.publish("mic", 1, b"a")
        self.box.publish("mic", 2, b"b")
        self.box.publish("screen", 1, b"v")
        self.box.publish("intent", 1, b"i")
        self.assertEqual([(await self.box.get()).source for _ in range(4)],
                         ["mic", "screen", "intent", "mic"])

    async def test_expiry_nonmonotonic_capture(self):
        self.box.publish("mic", 1, b"a", captured_at=100)
        self.box.publish("mic", 2, b"b", captured_at=99)
        self.clock.now = 101.1
        self.box.publish("intent", 1, b"i")
        self.assertEqual((await self.box.get()).sequence, 1)
        self.assertEqual((await self.box.get()).source, "intent")
        self.assertEqual(self.box.metrics()["expired"], 1)
        self.assertEqual(self.box.publish("screen", 1, b"x", captured_at=100), Publish.STALE)

    async def test_replay_survives_discard(self):
        self.box.publish("mic", 7, b"a")
        self.box.discard()
        self.assertEqual(self.box.publish("mic", 7, b"a"), Publish.REPLAY)
        self.assertEqual(self.box.publish("mic", 8, b"b"), Publish.ACCEPTED)

    async def test_close_unblocks_and_rejects(self):
        task = asyncio.create_task(self.box.get())
        await asyncio.sleep(0)
        self.box.close()
        with self.assertRaises(MailboxClosed):
            await asyncio.wait_for(task, 1)
        self.assertEqual(self.box.publish("mic", 1, b"a"), Publish.CLOSED)

    async def test_invalid_input(self):
        for source, seq, payload in [("bad", 1, b"x"), ("mic", True, b"x"),
                                    ("mic", 1, bytearray(b"x")), ("mic", 1, b"123456789")]:
            with self.subTest(source=source, seq=seq):
                with self.assertRaises(ValueError):
                    self.box.publish(source, seq, payload)
        with self.assertRaises(ValueError):
            self.box.publish("mic", 1, b"x", captured_at=101)
        with self.assertRaises(ValueError):
            StreamSpec(Modality.VISION, 2, 1, 8)

    async def test_burst_stays_bounded(self):
        for seq in range(1000):
            self.box.publish("screen", seq, b"x" * 8)
        self.assertEqual(self.box.metrics()["queued_events"], 1)
        self.assertEqual(self.box.metrics()["queued_bytes"], 8)
        self.assertEqual((await self.box.get()).sequence, 999)


class SchedulerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.box = Mailbox("desk")
        self.box.register("mic", StreamSpec(Modality.AUDIO, 4, 5, 128))
        self.scheduler = CognitiveScheduler(self.box, timeout=1)
        self.results = []
        self.done = asyncio.Event()

    def sink(self, event, context, value):
        self.results.append((event.sequence, context.generation, value))
        self.done.set()

    async def test_provider_and_close(self):
        async def handler(event, context):
            return event.payload.decode()
        task = asyncio.create_task(self.scheduler.serve(handler, self.sink))
        self.box.publish("mic", 1, b"hello")
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(self.results, [(1, 0, "hello")])

    async def test_interrupt_fences_cancellation_resistant_result(self):
        entered = asyncio.Event()
        async def handler(event, context):
            if event.sequence == 1:
                entered.set()
                try:
                    await asyncio.sleep(30)
                except asyncio.CancelledError:
                    return "late"
            return "fresh"
        task = asyncio.create_task(self.scheduler.serve(handler, self.sink))
        self.box.publish("mic", 1, b"old")
        await asyncio.wait_for(entered.wait(), 1)
        self.box.publish("mic", 2, b"queued")
        self.scheduler.interrupt()
        self.box.publish("mic", 3, b"new")
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(self.results, [(3, 1, "fresh")])
        self.assertEqual(self.box.metrics()["discarded"], 1)

    async def test_provider_exception_does_not_kill_loop(self):
        async def handler(event, context):
            if event.sequence == 1:
                raise RuntimeError("provider failed")
            return "ok"
        self.box.publish("mic", 1, b"x")
        self.box.publish("mic", 2, b"y")
        task = asyncio.create_task(self.scheduler.serve(handler, self.sink))
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(self.results, [(2, 0, "ok")])
        self.assertEqual(self.scheduler.metrics()["provider_errors"], 1)

    async def test_timeout_and_late_result(self):
        self.scheduler.timeout = 0.02
        async def handler(event, context):
            if event.sequence == 1:
                try:
                    await asyncio.sleep(30)
                except asyncio.CancelledError:
                    return "late"
            return "ok"
        self.box.publish("mic", 1, b"x")
        self.box.publish("mic", 2, b"y")
        task = asyncio.create_task(self.scheduler.serve(handler, self.sink))
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(self.results, [(2, 0, "ok")])
        self.assertGreaterEqual(self.scheduler.metrics().get("fenced", 0) +
                                self.scheduler.metrics().get("timeouts", 0), 1)

    async def test_sink_failure_and_recovery(self):
        async def handler(event, context):
            return "ok"
        def sink(event, context, value):
            if event.sequence == 1:
                raise ValueError("bad sink")
            self.sink(event, context, value)
        self.box.publish("mic", 1, b"x")
        self.box.publish("mic", 2, b"y")
        task = asyncio.create_task(self.scheduler.serve(handler, sink))
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(self.scheduler.metrics()["sink_errors"], 1)
        self.assertEqual(self.results, [(2, 0, "ok")])

    async def test_no_parallel_provider_per_body(self):
        entered = asyncio.Event()
        release = asyncio.Event()
        active = 0
        maximum = 0
        async def handler(event, context):
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            entered.set()
            await release.wait()
            active -= 1
            return event.sequence
        def sink(event, context, value):
            self.results.append(value)
            if len(self.results) == 2:
                self.done.set()
        self.box.publish("mic", 1, b"x")
        task = asyncio.create_task(self.scheduler.serve(handler, sink))
        await asyncio.wait_for(entered.wait(), 1)
        self.box.publish("mic", 2, b"y")
        with self.assertRaises(RuntimeError):
            await self.scheduler.serve(handler, sink)
        release.set()
        await asyncio.wait_for(self.done.wait(), 1)
        self.scheduler.close()
        await asyncio.wait_for(task, 1)
        self.assertEqual(maximum, 1)
        self.assertEqual(self.results, [1, 2])


    async def test_parent_cancellation_fences_suppressed_cancel(self):
        entered = asyncio.Event()
        async def handler(event, context):
            entered.set()
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                return "must not escape"
        self.box.publish("mic", 1, b"x")
        task = asyncio.create_task(self.scheduler.serve(handler, self.sink))
        await asyncio.wait_for(entered.wait(), 1)
        self.box.publish("mic", 2, b"queued")
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(task, 1)
        self.assertEqual(self.results, [])
        self.assertEqual(self.box.metrics()["queued_events"], 0)
        self.assertEqual(self.scheduler.generation, 1)

    async def test_independent_body_schedulers(self):
        other = Mailbox("other")
        other.register("mic", StreamSpec(Modality.AUDIO, 1, 5, 128))
        second = CognitiveScheduler(other)
        entered = asyncio.Event()
        release = asyncio.Event()
        async def slow(event, context):
            entered.set()
            await release.wait()
            return "slow"
        async def fast(event, context):
            return "fast"
        self.box.publish("mic", 1, b"x")
        other.publish("mic", 1, b"x")
        first_task = asyncio.create_task(self.scheduler.serve(slow, self.sink))
        await asyncio.wait_for(entered.wait(), 1)
        second_task = asyncio.create_task(second.serve(fast, self.sink))
        await asyncio.wait_for(self.done.wait(), 1)
        self.assertEqual(self.results, [(1, 0, "fast")])
        second.close()
        await asyncio.wait_for(second_task, 1)
        self.scheduler.close()
        await asyncio.wait_for(first_task, 1)

    async def test_media_proposal_does_not_create_action_authority(self):
        from laap.agi.realtime_fabric import Action, Journal, Runtime, SimulatedBody
        journal = Journal(":memory:")
        rt = Runtime(journal)
        device = SimulatedBody()
        rt.register_body("desk")
        rt.register("desk", "set", device.capability())
        try:
            frame = rt.observe("desk", 1, "sim:v1")
            async def handler(event, context):
                # The trusted host binds the frame; a model can propose args.
                return Action.from_frame(frame, "set", {"value": 7})
            proposals = []
            def sink(event, context, proposal):
                proposals.append(proposal)
                self.done.set()
            self.box.publish("mic", 1, b"request")
            task = asyncio.create_task(self.scheduler.serve(handler, sink))
            await asyncio.wait_for(self.done.wait(), 1)
            self.scheduler.close()
            await asyncio.wait_for(task, 1)
            self.assertEqual(device.calls, 0)
            self.assertEqual((await rt.dispatch(proposals[0])).status, "denied")
            self.assertEqual(device.calls, 0)
            rt.grant("desk", "set", 10)
            self.assertEqual((await rt.dispatch(proposals[0])).status, "verified")
            self.assertEqual(device.value, 7)
        finally:
            journal.close()
