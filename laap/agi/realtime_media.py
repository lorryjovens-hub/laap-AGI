"""Bounded in-process multimodal data plane (V7.1a).

Trusted capture adapters submit local monotonic timestamps. Media is untrusted
data, never authorization. One asyncio loop; one mailbox/consumer per body.
No network, model, or actuator is started by importing this module.
"""
from __future__ import annotations

import asyncio
import math
import time
from collections import Counter, deque
from dataclasses import dataclass
from enum import Enum
from typing import Awaitable, Callable, Any


class Modality(str, Enum):
    AUDIO = "audio"
    VISION = "vision"
    TELEMETRY = "telemetry"
    INTENT = "intent"


class Publish(str, Enum):
    ACCEPTED = "accepted"
    COALESCED = "coalesced"
    BACKPRESSURE = "backpressure"
    STALE = "stale"
    REPLAY = "replay"
    CLOSED = "closed"


class MailboxClosed(Exception):
    pass


def positive_int(value: int, maximum: int) -> bool:
    return type(value) is int and 0 < value <= maximum


def positive_seconds(value: float, maximum: float) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and 0 < value <= maximum


@dataclass(frozen=True, slots=True)
class StreamSpec:
    modality: Modality
    capacity: int
    max_age: float
    max_payload: int

    def __post_init__(self):
        if (not isinstance(self.modality, Modality)
                or not positive_int(self.capacity, 4096)
                or not positive_seconds(self.max_age, 300)
                or not positive_int(self.max_payload, 16 * 1024 * 1024)):
            raise ValueError("invalid stream specification")
        if self.latest and self.capacity != 1:
            raise ValueError("latest-value streams require capacity=1")

    @property
    def latest(self) -> bool:
        return self.modality in (Modality.VISION, Modality.TELEMETRY)


@dataclass(frozen=True, slots=True)
class MediaEvent:
    body: str
    source: str
    modality: Modality
    sequence: int
    captured_at: float
    received_at: float
    payload: bytes
    expires_at: float


class Mailbox:
    """Bounded per-body mailbox with fair round-robin consumption.

    Audio/intent are FIFO with explicit backpressure (no silent drops).
    Vision/telemetry coalesce the latest pending observation per stream.
    All streams can expire; retrying a rejected FIFO event is caller-owned.
    Sequence high-water marks advance only on admission.
    """

    def __init__(self, body: str, *, max_events: int = 64,
                 max_bytes: int = 4 * 1024 * 1024, max_sources: int = 16,
                 clock: Callable[[], float] = time.monotonic):
        if (not isinstance(body, str) or not 0 < len(body) <= 128
                or not positive_int(max_events, 65536)
                or not positive_int(max_bytes, 256 * 1024 * 1024)
                or not positive_int(max_sources, 256)):
            raise ValueError("invalid mailbox limits")
        self.body = body
        self.max_events = max_events
        self.max_bytes = max_bytes
        self.max_sources = max_sources
        self.clock = clock
        self._specs: dict[str, StreamSpec] = {}
        self._queues: dict[str, deque[MediaEvent]] = {}
        self._last: dict[str, int] = {}
        self._rotation: deque[str] = deque()
        self._count = self._bytes = 0
        self._next_expiry = math.inf
        self._wake = asyncio.Event()
        self._closed = False
        self._stats: Counter[str] = Counter()

    def register(self, source: str, spec: StreamSpec):
        if (self._closed or not isinstance(source, str) or not 0 < len(source) <= 128
                or source in self._specs or len(self._specs) >= self.max_sources
                or not isinstance(spec, StreamSpec)
                or spec.max_payload > self.max_bytes):
            raise ValueError("invalid source registration")
        self._specs[source] = spec
        self._queues[source] = deque()
        self._rotation.append(source)

    def _remove(self, q: deque[MediaEvent]) -> MediaEvent:
        event = q.popleft()
        self._count -= 1
        self._bytes -= len(event.payload)
        return event

    def _expire(self, now: float):
        # Fast path: most ingestion does not require a sweep. Capture times
        # can be nonmonotonic, so on expiry inspect all bounded entries.
        if now < self._next_expiry:
            return
        self._next_expiry = math.inf
        for source, q in self._queues.items():
            kept: deque[MediaEvent] = deque()
            while q:
                item = self._remove(q)
                if item.expires_at <= now:
                    self._stats["expired"] += 1
                else:
                    kept.append(item)
                    self._next_expiry = min(self._next_expiry, item.expires_at)
                    self._count += 1
                    self._bytes += len(item.payload)
            self._queues[source] = kept

    def _record(self, result: Publish) -> Publish:
        self._stats[result.value] += 1
        return result

    def publish(self, source: str, sequence: int, payload: bytes,
                *, captured_at: float | None = None) -> Publish:
        if self._closed:
            return self._record(Publish.CLOSED)
        if (not isinstance(source, str) or source not in self._specs
                or type(sequence) is not int or not 0 <= sequence < 2**63
                or type(payload) is not bytes):
            raise ValueError("invalid media event")
        spec = self._specs[source]
        if not 0 < len(payload) <= spec.max_payload:
            raise ValueError("invalid payload size")
        now = self.clock()
        captured = now if captured_at is None else captured_at
        if (type(captured) not in (int, float) or not math.isfinite(captured)
                or captured > now):
            raise ValueError("capture time must use the trusted local clock")
        if sequence <= self._last.get(source, -1):
            return self._record(Publish.REPLAY)
        if captured + spec.max_age <= now:
            return self._record(Publish.STALE)
        self._expire(now)
        q = self._queues[source]
        replacing = bool(q and spec.latest)
        removed_bytes = len(q[0].payload) if replacing else 0
        if ((not replacing and len(q) >= spec.capacity)
                or self._count + (0 if replacing else 1) > self.max_events
                or self._bytes - removed_bytes + len(payload) > self.max_bytes):
            return self._record(Publish.BACKPRESSURE)
        if replacing:
            self._remove(q)
        q.append(MediaEvent(self.body, source, spec.modality, sequence, captured,
                            now, payload, captured + spec.max_age))
        self._count += 1
        self._bytes += len(payload)
        self._last[source] = sequence
        self._next_expiry = min(self._next_expiry, captured + spec.max_age)
        self._wake.set()
        return self._record(Publish.COALESCED if replacing else Publish.ACCEPTED)

    async def get(self) -> MediaEvent:
        while True:
            if self._closed:
                raise MailboxClosed
            self._expire(self.clock())
            for _ in range(len(self._rotation)):
                source = self._rotation[0]
                self._rotation.rotate(-1)
                q = self._queues[source]
                if q:
                    self._stats["delivered"] += 1
                    return self._remove(q)
            self._wake.clear()
            await self._wake.wait()

    def discard(self) -> int:
        count = self._count
        for q in self._queues.values():
            q.clear()
        self._count = self._bytes = 0
        self._next_expiry = math.inf
        self._stats["discarded"] += count
        return count

    def close(self):
        self._closed = True
        self.discard()
        self._wake.set()

    def metrics(self) -> dict[str, int]:
        return {**self._stats, "queued_events": self._count,
                "queued_bytes": self._bytes, "registered_sources": len(self._specs)}


@dataclass(frozen=True, slots=True)
class CognitionContext:
    generation: int
    deadline: float


Handler = Callable[[MediaEvent, CognitionContext], Awaitable[Any]]
ResultSink = Callable[[MediaEvent, CognitionContext, Any], None]


class CognitiveScheduler:
    """Serial provider per body, independent ingestion, bounded outstanding work.

    A generation fence prevents interrupted provider outputs from reaching the
    sink even when a provider suppresses cancellation. The sink is synchronous,
    trusted and must not block; it receives proposals, not actuator authority.
    Provider deadlines are cooperative, not hard realtime.
    """

    def __init__(self, mailbox: Mailbox, *, timeout: float = 1.0):
        if not positive_seconds(timeout, 300):
            raise ValueError("invalid cognition timeout")
        self.mailbox = mailbox
        self.timeout = timeout
        self.generation = 0
        self._active: asyncio.Task | None = None
        self._serving = False
        self._closed = False
        self._stats: Counter[str] = Counter()

    def interrupt(self):
        self.generation += 1
        self.mailbox.discard()
        self._stats["interrupts"] += 1
        if self._active and not self._active.done():
            self._active.cancel()

    def close(self):
        self._closed = True
        self.interrupt()
        self.mailbox.close()

    async def serve(self, handler: Handler, sink: ResultSink):
        if self._serving or self._closed:
            raise RuntimeError("scheduler unavailable")
        self._serving = True
        try:
            while not self._closed:
                try:
                    event = await self.mailbox.get()
                except MailboxClosed:
                    break
                now = self.mailbox.clock()
                context = CognitionContext(self.generation,
                    min(event.expires_at, now + self.timeout))
                if context.deadline <= now:
                    self._stats["expired"] += 1
                    continue

                async def invoke():
                    return await handler(event, context)

                task = asyncio.create_task(invoke())
                self._active = task
                try:
                    async with asyncio.timeout(max(0.0,
                            context.deadline - self.mailbox.clock())):
                        result = await task
                    # A provider may suppress a propagated parent cancellation.
                    # Never publish a result when the serving task is cancelling.
                    if asyncio.current_task().cancelling():
                        raise asyncio.CancelledError
                    if (self._closed or context.generation != self.generation
                            or self.mailbox.clock() >= context.deadline):
                        self._stats["fenced"] += 1
                    else:
                        try:
                            sink(event, context, result)
                        except Exception:
                            self._stats["sink_errors"] += 1
                        else:
                            self._stats["delivered"] += 1
                except asyncio.TimeoutError:
                    self._stats["timeouts"] += 1
                except asyncio.CancelledError:
                    if asyncio.current_task().cancelling():
                        raise
                    self._stats["cancelled"] += 1
                except Exception:
                    self._stats["provider_errors"] += 1
                finally:
                    self._active = None
        except asyncio.CancelledError:
            self.interrupt()
            raise
        finally:
            self._serving = False

    def metrics(self) -> dict[str, int]:
        return {**self._stats, "generation": self.generation,
                "active": int(self._active is not None)}
