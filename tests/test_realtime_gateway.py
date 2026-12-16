import asyncio
import json
import time
import unittest

from laap.agi.realtime_media import MediaEvent, CognitionContext, Modality, Mailbox, StreamSpec, CognitiveScheduler
from laap.agi.realtime_gateway import (
    Gateway, Budget, Unavailable, BadOutput, decode_proposal, response_fragments,
    OpenAIResponses, OpenAITranscription,
)


def event(modality=Modality.INTENT, payload=b"hello", body="desk", source="input"):
    now = time.monotonic()
    return MediaEvent(body, source, modality, 1, now, now, payload, now + 5)


def ctx():
    return CognitionContext(3, time.monotonic() + 3)


def observation(text="ok"):
    return json.dumps({"kind": "observation", "text": text, "capability": None, "arguments": {}})


class Fake:
    def __init__(self, fragments=(), fail=False):
        self.fragments = fragments
        self.fail = fail
        self.calls = []
        self.closed = 0

    async def stream(self, event, max_output_tokens):
        self.calls.append(max_output_tokens)
        try:
            if self.fail:
                raise RuntimeError("secret error should not be emitted")
            for part in self.fragments:
                yield part
        finally:
            self.closed += 1


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_exact_route_denies_other_body(self):
        g = Gateway()
        p = Fake([observation()])
        g.register("a", p)
        g.route("desk", "input", Modality.INTENT, ("a",))
        with self.assertRaises(Unavailable):
            await g.handle(event(body="other"), ctx())
        self.assertEqual(p.calls, [])
        result = await g.handle(event(), ctx())
        self.assertEqual(result.proposal.text, "ok")
        self.assertEqual(result.generation, 3)

    async def test_fallback_total_budget(self):
        g = Gateway(budget=Budget(output_tokens=101))
        a, b = Fake(fail=True), Fake([observation()])
        g.register("a", a)
        g.register("b", b)
        g.route("desk", "input", Modality.INTENT, ("a", "b"))
        result = await g.handle(event(), ctx())
        self.assertEqual(a.calls + b.calls, [50, 51])
        self.assertEqual(result.reserved_output_tokens, 101)
        self.assertEqual(result.provider, "b")

    async def test_schema_and_output_bounds(self):
        for raw in ['{"kind":"observation","kind":"proposal"}',
                    '{"kind":"observation","text":"x","capability":null,"arguments":{"x":1}}',
                    '{"kind":"proposal","text":"x","capability":"set","arguments":{"x":NaN}}',
                    '{"kind":"proposal","text":"x","capability":"set","arguments":{},"grant":true}']:
            with self.assertRaises(BadOutput):
                decode_proposal(raw)
        g = Gateway(budget=Budget(max_output_bytes=64))
        a = Fake(["x" * 65])
        g.register("a", a)
        g.route("desk", "input", Modality.INTENT, ("a",))
        with self.assertRaises(Unavailable):
            await g.handle(event(), ctx())
        self.assertEqual(a.closed, 1)

    async def test_circuit_open_then_probe(self):
        now = [100.]
        g = Gateway(failure_threshold=1, cooldown=2, clock=lambda: now[0])
        p = Fake(fail=True)
        g.register("a", p)
        g.route("desk", "input", Modality.INTENT, ("a",))
        ev = MediaEvent("desk", "input", Modality.INTENT, 1, 100, 100, b"x", 200)
        for _ in range(2):
            with self.assertRaises(Unavailable):
                await g.handle(ev, CognitionContext(1, 200))
        self.assertEqual(len(p.calls), 1)
        now[0] += 3
        p.fail = False
        p.fragments = [observation()]
        await g.handle(ev, CognitionContext(1, 200))
        self.assertEqual(g.metrics()["open_circuits"], 0)

    async def test_timeout_fallback(self):
        class Slow:
            async def stream(self, event, max_output_tokens):
                await asyncio.sleep(10)
                yield observation()
        g = Gateway(budget=Budget(attempt_seconds=.02))
        g.register("slow", Slow())
        g.register("fast", Fake([observation()]))
        g.route("desk", "input", Modality.INTENT, ("slow", "fast"))
        self.assertEqual((await g.handle(event(), ctx())).provider, "fast")
        self.assertEqual(g.metrics()["active"], 0)

    async def test_cancel_no_fallback(self):
        entered = asyncio.Event()
        class Slow:
            async def stream(self, event, max_output_tokens):
                entered.set()
                await asyncio.sleep(10)
                yield observation()
        g = Gateway()
        g.register("a", Slow())
        b = Fake([observation()])
        g.register("b", b)
        g.route("desk", "input", Modality.INTENT, ("a", "b"))
        task = asyncio.create_task(g.handle(event(), ctx()))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(b.calls, [])
        self.assertEqual(g.metrics()["active"], 0)


    async def test_cancel_translated_to_error_does_not_failover(self):
        entered = asyncio.Event()
        class Resistant:
            async def stream(self, event, max_output_tokens):
                entered.set()
                try:
                    await asyncio.sleep(10)
                except asyncio.CancelledError:
                    raise RuntimeError("translated cancellation")
                yield observation()
        g = Gateway()
        g.register("a", Resistant())
        b = Fake([observation()])
        g.register("b", b)
        g.route("desk", "input", Modality.INTENT, ("a", "b"))
        task = asyncio.create_task(g.handle(event(), ctx()))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(b.calls, [])
        self.assertEqual(g.metrics()["active"], 0)

    async def test_concurrency_limit_across_bodies(self):
        entered, release = asyncio.Event(), asyncio.Event()
        class Slow:
            async def stream(self, event, max_output_tokens):
                entered.set()
                await release.wait()
                yield observation()
        g = Gateway()
        g.register("a", Slow())
        for body in ("desk", "other"):
            g.route(body, "input", Modality.INTENT, ("a",))
        task = asyncio.create_task(g.handle(event(), ctx()))
        await asyncio.wait_for(entered.wait(), 1)
        with self.assertRaises(Unavailable):
            await g.handle(event(body="other"), ctx())
        release.set()
        await task

    async def test_scheduler_gateway_boundary(self):
        box = Mailbox("desk")
        box.register("input", StreamSpec(Modality.INTENT, 2, 5, 128))
        scheduler = CognitiveScheduler(box, timeout=2)
        g = Gateway()
        g.register("a", Fake([observation()]))
        g.route("desk", "input", Modality.INTENT, ("a",))
        output, done = [], asyncio.Event()
        def sink(event, context, result):
            output.append(result)
            done.set()
        task = asyncio.create_task(scheduler.serve(g.handle, sink))
        box.publish("input", 1, b"hi")
        await asyncio.wait_for(done.wait(), 1)
        scheduler.close()
        await task
        self.assertEqual(output[0].proposal.kind, "observation")
        self.assertEqual(output[0].sequence, 1)


def sse(obj):
    return b"data: " + json.dumps(obj).encode() + b"\r\n\r\n"


def complete():
    return sse({"type": "response.completed", "response": {"status": "completed"}})


async def chunks(data):
    for i in range(0, len(data), 7):
        yield data[i:i+7]


class Content:
    def __init__(self, data):
        self.data = data
    def iter_chunked(self, size):
        return chunks(self.data)


class Response:
    def __init__(self, data, content_type="text/event-stream", status=200):
        self.status, self.content_type = status, content_type
        self.content = Content(data)
    async def __aenter__(self):
        return self
    async def __aexit__(self, *args):
        pass


class Session:
    def __init__(self, response):
        self.response = response
        self.requests = []
    def post(self, url, **kwargs):
        self.requests.append((url, kwargs))
        return self.response


class AdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_sse_split_and_completion(self):
        data = sse({"type":"response.output_text.delta","delta":"你好"}) + complete()
        self.assertEqual([x async for x in response_fragments(chunks(data))], ["你好"])
        with self.assertRaises(BadOutput):
            _ = [x async for x in response_fragments(chunks(data[:-8]))]

    async def test_responses_http_contract(self):
        data = sse({"type":"response.output_text.delta","delta":observation()}) + complete()
        session = Session(Response(data))
        p = OpenAIResponses(session, "test-key", "configured-model")
        g = Gateway()
        g.register("openai", p)
        g.route("desk", "input", Modality.VISION, ("openai",))
        result = await g.handle(event(Modality.VISION, b"\x89PNG\r\n\x1a\nfake"), ctx())
        self.assertEqual(result.proposal.text, "ok")
        url, request = session.requests[0]
        self.assertEqual(url, "https://api.openai.com/v1/responses")
        self.assertFalse(request["allow_redirects"])
        self.assertFalse(request["json"]["store"])
        self.assertEqual(request["json"]["input"][0]["content"][1]["type"], "input_image")

    async def test_audio_only_observation(self):
        class Form:
            def __init__(self):
                self.fields = []
            def add_field(self, *args, **kwargs):
                self.fields.append((args, kwargs))
        session = Session(Response(b'{"text":"hello"}', "application/json"))
        p = OpenAITranscription(session, "test-key", "configured-transcriber", form_factory=Form)
        g = Gateway()
        g.register("audio", p)
        g.route("desk", "input", Modality.AUDIO, ("audio",))
        out = await g.handle(event(Modality.AUDIO, b"RIFF0000WAVE"), ctx())
        self.assertEqual(out.proposal.kind, "observation")
        self.assertIsNone(out.proposal.capability)
        self.assertEqual(session.requests[0][0], "https://api.openai.com/v1/audio/transcriptions")

    async def test_truncated_response_never_releases_proposal(self):
        data = sse({"type":"response.output_text.delta","delta":observation()})
        g = Gateway()
        g.register("a", OpenAIResponses(Session(Response(data)), "test-key", "model"))
        g.route("desk", "input", Modality.INTENT, ("a",))
        with self.assertRaises(Unavailable):
            await g.handle(event(), ctx())


    async def test_refusal_and_incomplete_never_release_proposal(self):
        for terminal in ("response.refusal.done", "response.incomplete"):
            with self.subTest(terminal=terminal):
                data = sse({"type":"response.output_text.delta","delta":observation()})
                data += sse({"type":terminal})
                g = Gateway()
                g.register("a", OpenAIResponses(Session(Response(data)), "test-key", "model"))
                g.route("desk", "input", Modality.INTENT, ("a",))
                with self.assertRaises(Unavailable):
                    await g.handle(event(), ctx())
