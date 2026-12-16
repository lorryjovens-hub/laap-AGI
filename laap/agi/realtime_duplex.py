"""V7.1d Realtime voice protocol and bounded playback controller.

One asyncio loop, trusted host, no microphone or actuator opened on import.
The host owns consent, hardware playback acknowledgments and takeover.
"""
from __future__ import annotations

import asyncio
import base64
import binascii
import math
import re
import time
import uuid
from collections import Counter, deque
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Callable, Protocol
from urllib.parse import urlencode

from laap.agi.realtime_gateway import parse_json


RATE = 24000
BYTES_PER_SECOND = RATE * 2
MAX_INPUT = 4800  # 100 ms of mono PCM16LE
MAX_DELTA = 65536
MAX_WIRE = 512 * 1024


class DuplexError(Exception):
    """Sanitized protocol or transport failure; restart with a new session."""


def identifier(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
        raise DuplexError("invalid event identifier")
    return value


def pcm(data, limit):
    if type(data) is not bytes or not 0 < len(data) <= limit or len(data) % 2:
        raise DuplexError("invalid PCM16LE chunk")
    return data


@dataclass(frozen=True, slots=True)
class Config:
    model: str
    voice: str
    buffer_ms: int = 2000
    max_output_tokens: int = 1024

    def __post_init__(self):
        identifier(self.model)
        identifier(self.voice)
        if (type(self.buffer_ms) is not int or not 200 <= self.buffer_ms <= 10000
                or type(self.max_output_tokens) is not int
                or not 1 <= self.max_output_tokens <= 4096):
            raise ValueError("invalid voice configuration")

    def update(self):
        return {"type": "session.update", "session": {
            "type": "realtime", "output_modalities": ["audio"],
            "instructions": "Respond conversationally. You have no tools or device authority.",
            "tools": [], "tool_choice": "none",
            "audio": {
                "input": {"format": {"type": "audio/pcm", "rate": RATE},
                          "turn_detection": {"type": "server_vad",
                              "create_response": False, "interrupt_response": False}},
                "output": {"format": {"type": "audio/pcm", "rate": RATE},
                           "voice": self.voice}},
            "max_output_tokens": self.max_output_tokens}}


@dataclass(frozen=True, slots=True)
class Playback:
    token: str
    generation: int
    data: bytes


class DuplexState:
    """Deterministic protocol reducer. The caller must send returned commands in order.

    One response at a time; explicit creation after server VAD commit.
    Stop callback must synchronously flush hardware playback, returning bytes
    actually played from the outstanding lease (or zero if unknown).
    Bytes already acknowledged are not counted again. No output is a command.
    """

    def __init__(self, config: Config, *, stop: Callable[[Playback | None], int],
                 on_interrupt: Callable[[], None] = lambda: None,
                 clock: Callable[[], float] = time.monotonic):
        self.config, self.stop, self.on_interrupt, self.clock = config, stop, on_interrupt, clock
        self.ready = self.closed = self.speaking = False
        self.generation = 0
        self.pending_turn = False
        self.pending_nonce: str | None = None
        self.request_generation = 0
        self.response_id: str | None = None
        self.cancelled = False
        self.item: tuple[str, int] | None = None
        self.truncating: tuple[str, int, int] | None = None
        self.truncate_sent = False
        self.committed_items: set[str] = set()
        self.queue: deque[bytes] = deque()
        self.queued_bytes = 0
        self.inflight: Playback | None = None
        self.played = 0
        self.received = 0
        self.request_at: float | None = None
        self.first_audio_ms: float | None = None
        self.stats: Counter[str] = Counter()

    def _ensure_live(self):
        if self.closed or not self.ready:
            raise DuplexError("voice session not ready")

    def microphone(self, data: bytes):
        self._ensure_live()
        data = pcm(data, MAX_INPUT)
        self.stats["input_bytes"] += len(data)
        return {"type": "input_audio_buffer.append",
                "audio": base64.b64encode(data).decode("ascii")}

    def pull(self, max_bytes=1920) -> Playback | None:
        """Lease up to 40 ms by default. Exactly one outstanding lease."""
        if type(max_bytes) is not int or max_bytes <= 0 or max_bytes > MAX_INPUT or max_bytes % 2:
            raise ValueError("invalid playback lease size")
        if self.closed or self.inflight or not self.queue:
            return None
        data = self.queue.popleft()
        if len(data) > max_bytes:
            self.queue.appendleft(data[max_bytes:])
            data = data[:max_bytes]
        self.queued_bytes -= len(data)
        self.inflight = Playback(uuid.uuid4().hex, self.generation, data)
        return self.inflight

    def acknowledge(self, token: str) -> bool:
        """Host confirms the entire lease has actually played, not merely queued."""
        if self.inflight is None or self.inflight.token != token or self.closed:
            return False
        self.played += len(self.inflight.data)
        self.stats["played_bytes"] += len(self.inflight.data)
        self.inflight = None
        return True

    def _flush(self):
        lease = self.inflight
        try:
            partial = self.stop(lease)
            if (type(partial) is not int or partial < 0 or partial % 2
                    or partial > (len(lease.data) if lease else 0)):
                raise DuplexError("invalid playback stop acknowledgment")
            self.played += partial
            self.stats["played_bytes"] += partial
        finally:
            self.queue.clear()
            self.queued_bytes = 0
            self.inflight = None

    def _truncate(self):
        if self.item is None or self.truncate_sent:
            return []
        item, index = self.item
        ms = self.played * 1000 // BYTES_PER_SECOND
        self.truncating = (item, index, ms)
        self.truncate_sent = True
        return [{"type": "conversation.item.truncate", "item_id": item,
                 "content_index": index, "audio_end_ms": ms}]

    def _interrupt(self):
        self.generation += 1
        self.stats["interrupts"] += 1
        self.pending_turn = False
        self._flush()
        self.on_interrupt()
        commands = []
        if self.response_id and not self.cancelled:
            self.cancelled = True
            commands.append({"type": "response.cancel", "response_id": self.response_id})
        if self.item and (self.response_id or self.played < self.received):
            commands.extend(self._truncate())
        return commands

    def interrupt(self):
        self._ensure_live()
        return self._interrupt()

    def _maybe_create(self):
        if (self.closed or not self.ready or self.speaking or not self.pending_turn
                or self.pending_nonce or self.response_id or self.truncating
                or self.queue or self.inflight):
            return []
        self.pending_turn = False
        self.pending_nonce = uuid.uuid4().hex
        self.request_generation = self.generation
        self.cancelled = False
        self.item = None
        self.truncate_sent = False
        self.played = self.received = 0
        self.request_at = self.clock()
        self.first_audio_ms = None
        return [{"type": "response.create", "response": {
            "metadata": {"laap_nonce": self.pending_nonce},
            "output_modalities": ["audio"], "tools": [],
            "max_output_tokens": self.config.max_output_tokens}}]

    def _session_updated(self, event):
        try:
            session = event["session"]
            audio = session["audio"]
            vad = audio["input"]["turn_detection"]
            for direction in ("input", "output"):
                fmt = audio[direction]["format"]
                if fmt["type"] != "audio/pcm" or fmt["rate"] != RATE:
                    raise ValueError
            if (session["type"] != "realtime" or vad["type"] != "server_vad"
                    or vad["create_response"] is not False
                    or vad["interrupt_response"] is not False
                    or session.get("tools") != []
                    or session.get("output_modalities") != ["audio"]):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            raise DuplexError("unexpected negotiated voice configuration") from None
        self.ready = True

    def event(self, event: dict):
        if self.closed or type(event) is not dict:
            raise DuplexError("invalid session event")
        kind = event.get("type")
        if type(kind) is not str:
            raise DuplexError("missing event type")
        if kind == "error":
            # Never log server error bodies. Even cancel races require a new session.
            raise DuplexError("server rejected voice event")
        if kind == "session.updated":
            if self.ready:
                raise DuplexError("unexpected session reconfiguration")
            self._session_updated(event)
            return []
        if kind == "session.created":
            return []
        if not self.ready:
            raise DuplexError("event before session negotiation")
        if kind == "input_audio_buffer.speech_started":
            if self.speaking:
                return []
            self.speaking = True
            return self._interrupt()
        if kind == "input_audio_buffer.speech_stopped":
            self.speaking = False
            return self._maybe_create()
        if kind == "input_audio_buffer.committed":
            item_id = identifier(event.get("item_id"))
            if item_id in self.committed_items:
                self.stats["duplicate_commits"] += 1
                return []
            if len(self.committed_items) >= 4096:
                raise DuplexError("session turn limit reached")
            self.committed_items.add(item_id)
            self.pending_turn = True
            return self._maybe_create()
        if kind == "response.created":
            response = event.get("response")
            if type(response) is not dict or type(response.get("metadata")) is not dict:
                raise DuplexError("unmatched response")
            if (not self.pending_nonce or self.response_id
                    or response["metadata"].get("laap_nonce") != self.pending_nonce):
                raise DuplexError("unmatched response")
            self.response_id = identifier(response.get("id"))
            self.pending_nonce = None
            if self.request_generation != self.generation:
                self.cancelled = True
                return [{"type": "response.cancel", "response_id": self.response_id}]
            return []
        if kind == "response.output_item.added":
            if event.get("response_id") == self.response_id and self.response_id:
                item = event.get("item")
                if type(item) is not dict or item.get("type") not in ("message", "reasoning"):
                    raise DuplexError("unexpected output item")
            return []
        if kind == "response.content_part.added":
            if event.get("response_id") != self.response_id or not self.response_id:
                return []
            part = event.get("part")
            if type(part) is not dict:
                raise DuplexError("invalid content part")
            if part.get("type") in ("audio", "output_audio"):
                index = event.get("content_index")
                if type(index) is not int or not 0 <= index <= 16:
                    raise DuplexError("invalid audio content index")
                item = (identifier(event.get("item_id")), index)
                if self.item is not None and item != self.item:
                    raise DuplexError("multiple audio items not supported")
                self.item = item
                if self.cancelled or self.request_generation != self.generation:
                    return self._truncate()
            return []
        if kind == "response.output_audio.delta":
            if event.get("response_id") != self.response_id or not self.response_id:
                self.stats["stale_audio"] += 1
                return []
            index = event.get("content_index")
            if type(index) is not int or not 0 <= index <= 16:
                raise DuplexError("invalid audio content index")
            item = (identifier(event.get("item_id")), index)
            if self.item is not None and item != self.item:
                raise DuplexError("multiple audio items not supported")
            self.item = item
            delta = event.get("delta")
            if type(delta) is not str or len(delta) > ((MAX_DELTA + 2)//3)*4:
                raise DuplexError("invalid audio delta")
            try:
                data = pcm(base64.b64decode(delta, validate=True), MAX_DELTA)
            except (ValueError, binascii.Error):
                raise DuplexError("invalid audio encoding") from None
            self.received += len(data)
            if self.cancelled or self.request_generation != self.generation:
                self.stats["stale_audio"] += 1
                # A cancel may arrive before the first audio delta. Truncate
                # as soon as the item identity is known.
                return self._truncate()
            outstanding = len(self.inflight.data) if self.inflight else 0
            if self.queued_bytes + outstanding + len(data) > self.config.buffer_ms * 48:
                self.stats["overflows"] += 1
                return self._interrupt()
            if self.first_audio_ms is None and self.request_at is not None:
                self.first_audio_ms = (self.clock() - self.request_at) * 1000
            self.queue.append(data)
            self.queued_bytes += len(data)
            self.stats["output_bytes"] += len(data)
            return []
        if kind == "conversation.item.truncated":
            actual = (event.get("item_id"), event.get("content_index"), event.get("audio_end_ms"))
            if self.truncating is None or actual != self.truncating:
                raise DuplexError("unmatched truncation acknowledgment")
            self.truncating = None
            return self._maybe_create()
        if kind == "response.done":
            response = event.get("response")
            if type(response) is not dict or not self.response_id or response.get("id") != self.response_id:
                raise DuplexError("unmatched terminal response")
            status = response.get("status")
            if status not in ("completed", "cancelled", "failed", "incomplete"):
                raise DuplexError("invalid response terminal state")
            # Do not continue with unheard audio whose identity is unavailable.
            if self.cancelled and self.item is None:
                for item in response.get("output") or []:
                    if type(item) is dict and any(type(part) is dict and
                            part.get("type") in ("audio", "output_audio")
                            for part in item.get("content") or []):
                        raise DuplexError("cancelled audio identity unavailable")
            self.response_id = None
            self.stats["response_" + status] += 1
            if status in ("failed", "incomplete"):
                raise DuplexError("voice response failed or incomplete")
            if status == "cancelled" and not self.cancelled:
                return self._interrupt()
            return self._maybe_create()
        if kind == "response.function_call_arguments.delta" or kind == "response.function_call_arguments.done":
            raise DuplexError("unexpected tool call")
        # Other informational events (including transcripts) are never commands.
        return []

    def after_playback(self):
        """Host calls after acknowledging playback to release a pending turn."""
        return self._maybe_create()

    def close(self):
        if not self.closed:
            self.closed = True
            self.ready = False
            self.generation += 1
            self._flush()
            self.on_interrupt()

    def metrics(self):
        return {**self.stats, "queued_bytes": self.queued_bytes,
                "inflight_bytes": len(self.inflight.data) if self.inflight else 0,
                "generation": self.generation, "first_audio_ms": self.first_audio_ms}


class Transport(Protocol):
    async def send(self, event: dict): ...
    async def receive(self) -> dict: ...
    async def close(self): ...


class DuplexSession:
    """One reader, serialized state/commands, no hidden reconnect or input queue.

    Audio producer must await append before submitting another chunk. Concurrent
    audio submissions are rejected, not silently dropped or buffered.
    """

    def __init__(self, state: DuplexState, transport: Transport, *, send_timeout=2.0):
        if type(send_timeout) not in (int, float) or not math.isfinite(send_timeout) or not 0 < send_timeout <= 30:
            raise ValueError("invalid send timeout")
        self.state, self.transport, self.send_timeout = state, transport, send_timeout
        self.lock = asyncio.Lock()
        self.reading = self.appending = self.started = False

    async def _send(self, commands):
        for command in commands:
            async with asyncio.timeout(self.send_timeout):
                await self.transport.send(command)

    async def start(self):
        async with self.lock:
            if self.started or self.state.closed:
                raise DuplexError("session unavailable")
            self.started = True
            try:
                await self._send([self.state.config.update()])
            except BaseException:
                await self.close()
                raise

    async def append(self, data):
        if self.appending:
            raise DuplexError("concurrent input: producer must backpressure")
        self.appending = True
        try:
            async with self.lock:
                command = self.state.microphone(data)
                try:
                    await self._send([command])
                except BaseException:
                    await self.close()
                    raise
        finally:
            self.appending = False

    async def receive_once(self):
        if not self.started or self.reading or self.state.closed:
            raise DuplexError("reader unavailable")
        self.reading = True
        try:
            event = await self.transport.receive()
            async with self.lock:
                await self._send(self.state.event(event))
        except BaseException:
            await self.close()
            raise
        finally:
            self.reading = False

    async def run(self):
        while not self.state.closed:
            await self.receive_once()

    async def interrupt(self):
        async with self.lock:
            try:
                await self._send(self.state.interrupt())
            except BaseException:
                await self.close()
                raise

    async def acknowledge(self, token):
        async with self.lock:
            if not self.state.acknowledge(token):
                return False
            try:
                await self._send(self.state.after_playback())
            except BaseException:
                await self.close()
                raise
            return True

    async def close(self):
        try:
            self.state.close()
        finally:
            await self.transport.close()


class WebSocketTransport:
    """aiohttp WebSocket adapter, session is host-owned."""
    def __init__(self, ws):
        self.ws = ws

    async def send(self, event):
        await self.ws.send_json(event)

    async def receive(self):
        msg = await self.ws.receive()
        # aiohttp.WSMsgType.TEXT has name TEXT; avoid importing optional deps.
        if getattr(msg.type, "name", "") != "TEXT" or type(msg.data) is not str:
            raise DuplexError("voice socket closed or invalid message")
        try:
            if len(msg.data.encode("utf-8")) > MAX_WIRE:
                raise ValueError
            event = parse_json(msg.data)
        except (ValueError, UnicodeError, RecursionError):
            raise DuplexError("invalid voice wire event") from None
        if type(event) is not dict:
            raise DuplexError("invalid voice wire event")
        return event

    async def close(self):
        await self.ws.close()


@asynccontextmanager
async def connect_openai(http_session, api_key: str, config: Config, *,
                         consent: bool, stop, on_interrupt=lambda: None):
    """Explicit consent required. No capture, replay, tools or auto reconnect."""
    if consent is not True or not api_key:
        raise ValueError("explicit remote voice consent and key required")
    url = "wss://api.openai.com/v1/realtime?" + urlencode({"model": config.model})
    async with http_session.ws_connect(url, headers={"Authorization": "Bearer " + api_key},
            max_msg_size=MAX_WIRE, heartbeat=20, compress=0) as ws:
        state = DuplexState(config, stop=stop, on_interrupt=on_interrupt)
        session = DuplexSession(state, WebSocketTransport(ws))
        try:
            await session.start()
            yield session
        finally:
            await session.close()
