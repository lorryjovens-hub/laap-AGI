import asyncio
import base64
import json
import unittest

from laap.agi.realtime_duplex import (
    Config, DuplexState, DuplexSession, DuplexError, connect_openai,
    MAX_INPUT,
)


def updated(config):
    return {"type": "session.updated", "session": config.update()["session"]}


def event(kind, **kwargs):
    return {"type": kind, **kwargs}


def created(command, rid="resp_1"):
    return event("response.created", response={"id": rid,
        "metadata": command["response"]["metadata"]})


def delta(data=b"\x00\x00"*480, rid="resp_1", item="item_1"):
    return event("response.output_audio.delta", response_id=rid, item_id=item,
                 content_index=0, delta=base64.b64encode(data).decode())


def done(rid="resp_1", status="completed"):
    return event("response.done", response={"id":rid,"status":status})


class StateTests(unittest.TestCase):
    def setUp(self):
        self.stops = []
        self.interrupts = []
        self.config = Config("configured-model", "marin", buffer_ms=200)
        self.s = DuplexState(self.config, stop=lambda lease: self.stops.append(lease) or 0,
                             on_interrupt=lambda: self.interrupts.append(True))
        self.s.event(updated(self.config))

    def turn(self, rid="resp_1"):
        self.s.event(event("input_audio_buffer.speech_started"))
        self.s.event(event("input_audio_buffer.speech_stopped"))
        command, = self.s.event(event("input_audio_buffer.committed", item_id="user_1"))
        self.s.event(created(command,rid))
        return command

    def test_negotiation_and_pcm(self):
        self.assertEqual(self.s.microphone(b"\x00\x01")["audio"], "AAE=")
        for data in (b"x", b"", b"x"*(MAX_INPUT+2)):
            with self.assertRaises(DuplexError):
                self.s.microphone(data)
        bad = updated(self.config)
        bad["session"]["audio"]["input"]["turn_detection"]["create_response"] = True
        with self.assertRaises(DuplexError):
            self.s.event(bad)

    def test_duplex_ingestion_during_audio(self):
        self.turn()
        self.s.event(delta())
        lease = self.s.pull()
        self.assertIsNotNone(lease)
        self.assertIsNone(self.s.pull())
        self.assertEqual(self.s.microphone(b"\x00\x00")["type"], "input_audio_buffer.append")
        self.assertTrue(self.s.acknowledge(lease.token))
        self.assertFalse(self.s.acknowledge(lease.token))
        self.s.event(done())
        self.assertEqual(self.s.metrics()["played_bytes"], 960)

    def test_barge_in_truncates_only_played_audio(self):
        self.turn()
        self.s.event(delta(b"x"*1920))
        lease = self.s.pull(960)
        self.s.acknowledge(lease.token)
        lease2 = self.s.pull(480)
        commands = self.s.event(event("input_audio_buffer.speech_started"))
        self.assertEqual(commands[0]["type"], "response.cancel")
        self.assertEqual(commands[1], event("conversation.item.truncate",
            item_id="item_1",content_index=0,audio_end_ms=20))
        self.assertFalse(self.s.acknowledge(lease2.token))
        self.assertIsNone(self.s.pull())
        self.s.event(delta())
        self.assertIsNone(self.s.pull())
        self.s.event(event("input_audio_buffer.speech_stopped"))
        self.assertEqual(self.s.event(event("input_audio_buffer.committed", item_id="user_2")), [])
        self.assertEqual(self.s.event(done(status="cancelled")), [])
        command, = self.s.event(event("conversation.item.truncated",
            item_id="item_1",content_index=0,audio_end_ms=20))
        self.s.event(created(command,"resp_2"))
        self.s.event(delta(rid="resp_1"))
        self.assertIsNone(self.s.pull())
        self.s.event(delta(rid="resp_2",item="item_2"))
        self.assertIsNotNone(self.s.pull())

    def test_completed_response_playback_can_be_interrupted(self):
        self.turn()
        self.s.event(delta())
        self.s.event(done())
        commands = self.s.event(event("input_audio_buffer.speech_started"))
        self.assertEqual([x["type"] for x in commands], ["conversation.item.truncate"])
        self.assertIsNone(self.s.pull())

    def test_late_created_after_interrupt(self):
        command, = self.s.event(event("input_audio_buffer.committed", item_id="user_1"))
        self.s.interrupt()
        cancel, = self.s.event(created(command))
        self.assertEqual(cancel["type"], "response.cancel")
        truncate, = self.s.event(delta())
        self.assertEqual(truncate["audio_end_ms"], 0)
        self.assertIsNone(self.s.pull())

    def test_overflow_fails_closed(self):
        self.turn()
        self.s.event(delta(b"x"*8000))
        commands = self.s.event(delta(b"x"*2000))
        self.assertEqual([x["type"] for x in commands],
                         ["response.cancel","conversation.item.truncate"])
        self.assertEqual(self.s.metrics()["queued_bytes"], 0)
        self.assertEqual(self.s.metrics()["overflows"], 1)

    def test_partial_hardware_stop_ack(self):
        self.turn()
        self.s.event(delta())
        self.s.pull()
        self.s.stop = lambda lease: 480 if lease else 0
        commands = self.s.interrupt()
        self.assertEqual(commands[1]["audio_end_ms"], 10)

    def test_unmatched_and_malformed_events(self):
        self.turn()
        for bad in (event("response.output_audio.delta", response_id="resp_1",
                          item_id="item_1",content_index=0,delta="!"),
                    done("other"),
                    event("response.function_call_arguments.done")):
            with self.assertRaises(DuplexError):
                self.s.event(bad)

    def test_truncate_ack_then_late_audio_does_not_repeat(self):
        self.turn()
        self.s.event(delta())
        commands = self.s.interrupt()
        truncate = commands[-1]
        ack = dict(truncate, type="conversation.item.truncated")
        self.assertEqual(self.s.event(ack), [])
        self.assertEqual(self.s.event(delta()), [])
        self.assertIsNone(self.s.pull())
        self.assertEqual(self.s.event(done(status="cancelled")), [])

    def test_duplicate_commit_never_creates_second_response(self):
        self.turn()
        self.s.event(done())
        self.assertEqual(self.s.event(event("input_audio_buffer.committed", item_id="user_1")), [])
        self.assertEqual(self.s.metrics()["duplicate_commits"], 1)

    def test_cancel_before_first_delta_tracks_content_part(self):
        self.turn()
        self.s.interrupt()
        command, = self.s.event(event("response.content_part.added",
            response_id="resp_1", item_id="item_1", content_index=0, part={"type":"audio"}))
        self.assertEqual(command["audio_end_ms"], 0)
        self.assertEqual(self.s.event(delta()), [])

    def test_interruption_truncates_even_when_received_audio_is_played(self):
        self.turn()
        self.s.event(delta())
        lease = self.s.pull()
        self.s.acknowledge(lease.token)
        commands = self.s.interrupt()
        self.assertEqual(commands[-1]["audio_end_ms"], 20)

    def test_unexpected_tool_output_item(self):
        self.turn()
        with self.assertRaises(DuplexError):
            self.s.event(event("response.output_item.added", response_id="resp_1",
                               item={"type":"function_call"}))

    def test_close_clears_and_fences(self):
        self.turn()
        self.s.event(delta())
        lease = self.s.pull()
        self.s.close()
        self.assertFalse(self.s.acknowledge(lease.token))
        self.assertIsNone(self.s.pull())
        with self.assertRaises(DuplexError):
            self.s.microphone(b"xx")

    def test_pending_turn_waits_for_playback(self):
        self.turn()
        self.s.event(delta())
        self.s.event(done())
        self.assertEqual(self.s.event(event("input_audio_buffer.committed", item_id="user_2")), [])
        lease = self.s.pull()
        self.s.acknowledge(lease.token)
        self.assertEqual(self.s.after_playback()[0]["type"],"response.create")


class FakeTransport:
    def __init__(self):
        self.incoming = asyncio.Queue()
        self.sent = []
        self.closed = False
    async def send(self, value):
        self.sent.append(value)
    async def receive(self):
        return await self.incoming.get()
    async def close(self):
        self.closed = True


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.config = Config("configured-model","marin")
        self.state = DuplexState(self.config, stop=lambda lease: 0)
        self.transport = FakeTransport()
        self.session = DuplexSession(self.state,self.transport)
        await self.session.start()
        self.transport.incoming.put_nowait(updated(self.config))
        await self.session.receive_once()

    async def asyncTearDown(self):
        await self.session.close()

    async def inject(self,value):
        self.transport.incoming.put_nowait(value)
        await self.session.receive_once()

    async def test_full_wire_turn_and_interrupt(self):
        await self.session.append(b"xx")
        await self.inject(event("input_audio_buffer.speech_started"))
        await self.inject(event("input_audio_buffer.speech_stopped"))
        await self.inject(event("input_audio_buffer.committed", item_id="user_1"))
        await self.inject(created(self.transport.sent[-1]))
        await self.inject(delta())
        lease = self.state.pull()
        self.assertTrue(await self.session.acknowledge(lease.token))
        await self.inject(delta())
        await self.session.interrupt()
        self.assertEqual(self.transport.sent[-1]["audio_end_ms"],20)
        self.assertEqual(self.transport.sent[-2]["type"],"response.cancel")
        self.assertIsNone(self.state.pull())

    async def test_reader_failure_closes(self):
        with self.assertRaises(DuplexError):
            await self.inject(event("error"))
        self.assertTrue(self.transport.closed)
        self.assertTrue(self.state.closed)

    async def test_input_backpressure_and_timeout(self):
        entered = asyncio.Event()
        async def stalled(value):
            entered.set()
            await asyncio.sleep(10)
        self.transport.send = stalled
        self.session.send_timeout = .02
        task = asyncio.create_task(self.session.append(b"xx"))
        await asyncio.wait_for(entered.wait(),1)
        with self.assertRaises(DuplexError):
            await self.session.append(b"xx")
        with self.assertRaises(TimeoutError):
            await task
        self.assertTrue(self.state.closed)

    async def test_cancel_reader_closes_transport(self):
        task = asyncio.create_task(self.session.receive_once())
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(self.transport.closed)

    async def test_no_remote_without_consent(self):
        class NoNetwork:
            def ws_connect(self, *args, **kwargs):
                raise AssertionError("must not connect")
        with self.assertRaises(ValueError):
            async with connect_openai(NoNetwork(),"key",self.config,consent=False,stop=lambda x:0):
                pass

    async def test_interrupt_revokes_existing_runtime_grant(self):
        from laap.agi.realtime_fabric import Journal, Runtime, SimulatedBody
        from laap.agi.realtime_media import Mailbox, CognitiveScheduler
        journal = Journal(":memory:")
        try:
            rt = Runtime(journal)
            rt.register_body("desk")
            rt.register("desk","set",SimulatedBody().capability())
            rt.grant("desk","set",10)
            scheduler = CognitiveScheduler(Mailbox("desk"))
            def host_interrupt():
                scheduler.interrupt()
                rt.takeover("desk")
            self.state.on_interrupt = host_interrupt
            await self.inject(event("input_audio_buffer.speech_started"))
            self.assertIn("desk",rt.paused)
            self.assertFalse(rt.grants)
            self.assertEqual(scheduler.generation,1)
            self.state.on_interrupt = lambda:None
        finally:
            journal.close()
