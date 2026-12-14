from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Deque

from .streaming import StreamChunk


class StreamPriority(IntEnum):
    """Lower numeric value is scheduled earlier."""

    CONTROL = 0
    INTERACTIVE = 1
    AUDIO = 2
    VIDEO = 3
    BULK = 4


@dataclass(frozen=True)
class ScheduledChunk:
    chunk: StreamChunk
    priority: StreamPriority
    enqueued_at_ms: int
    aligned_timestamp_ms: int


@dataclass
class SchedulerMetrics:
    accepted: int = 0
    delivered: int = 0
    dropped_video: int = 0
    dropped_bulk: int = 0
    evicted_video: int = 0
    evicted_bulk: int = 0
    rejected_cancelled: int = 0
    rejected_sequence: int = 0
    queue_wait_ms_total: int = 0
    max_queue_depth: int = 0


@dataclass
class MediaClockAligner:
    """Per-stream media clock offset estimator with monotonic output."""

    smoothing: float = 0.08
    max_abs_offset_ms: int = 120_000
    _offsets: dict[str, float] = field(default_factory=dict, init=False)
    _last_aligned: dict[str, int] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if not 0.0 < self.smoothing <= 1.0:
            raise ValueError("smoothing must be in (0, 1]")
        if self.max_abs_offset_ms < 0:
            raise ValueError("max_abs_offset_ms must be non-negative")

    def align(self, stream_id: str, media_timestamp_ms: int, received_at_ms: int) -> int:
        if not stream_id:
            raise ValueError("stream_id is required")
        if isinstance(media_timestamp_ms, bool) or not isinstance(media_timestamp_ms, int):
            raise ValueError("media_timestamp_ms must be an integer")
        if isinstance(received_at_ms, bool) or not isinstance(received_at_ms, int):
            raise ValueError("received_at_ms must be an integer")
        sample = received_at_ms - media_timestamp_ms
        if abs(sample) > self.max_abs_offset_ms:
            raise ValueError("media clock offset exceeds configured bound")
        previous_offset = self._offsets.get(stream_id)
        offset = float(sample) if previous_offset is None else (
            previous_offset * (1.0 - self.smoothing) + sample * self.smoothing
        )
        self._offsets[stream_id] = offset
        candidate = int(round(media_timestamp_ms + offset))
        previous = self._last_aligned.get(stream_id)
        aligned = candidate if previous is None else max(previous, candidate)
        self._last_aligned[stream_id] = aligned
        return aligned

    def forget(self, stream_id: str) -> None:
        self._offsets.pop(stream_id, None)
        self._last_aligned.pop(stream_id, None)


@dataclass
class StreamingCognitiveScheduler:
    """Bounded, cancellation-aware scheduler for realtime semantic/media chunks.

    Control and interactive traffic preempt lower-priority traffic. Bulk work
    is evicted first; stale video is replaced by newer video frames. If the
    queue only contains equal- or higher-priority traffic, producers wait for
    capacity instead of silently discarding protected chunks.
    """

    max_queue: int = 256
    max_high_priority_burst: int = 8
    producer_wait_timeout: float = 2.0
    clock: MediaClockAligner = field(default_factory=MediaClockAligner)
    metrics: SchedulerMetrics = field(default_factory=SchedulerMetrics, init=False)

    def __post_init__(self) -> None:
        if isinstance(self.max_queue, bool) or not isinstance(self.max_queue, int) or self.max_queue < 1:
            raise ValueError("max_queue must be a positive integer")
        if isinstance(self.max_high_priority_burst, bool) or not isinstance(self.max_high_priority_burst, int) or self.max_high_priority_burst < 1:
            raise ValueError("max_high_priority_burst must be a positive integer")
        if not math.isfinite(self.producer_wait_timeout) or self.producer_wait_timeout <= 0:
            raise ValueError("producer_wait_timeout must be finite and positive")
        self._items: Deque[ScheduledChunk] = deque()
        self._condition = asyncio.Condition()
        self._last_sequence: dict[str, int] = {}
        self._cancelled: set[str] = set()
        self._closed = False
        self._high_priority_burst = 0

    @property
    def queue_depth(self) -> int:
        return len(self._items)

    @property
    def closed(self) -> bool:
        return self._closed

    async def submit(
        self,
        chunk: StreamChunk,
        *,
        priority: StreamPriority,
        received_at_ms: int | None = None,
    ) -> bool:
        if not isinstance(priority, StreamPriority):
            raise ValueError("priority must be a StreamPriority")
        if not chunk.stream_id:
            raise ValueError("stream_id is required")
        if isinstance(chunk.sequence, bool) or not isinstance(chunk.sequence, int) or chunk.sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        if isinstance(chunk.timestamp_ms, bool) or not isinstance(chunk.timestamp_ms, int) or chunk.timestamp_ms < 0:
            raise ValueError("timestamp_ms must be a non-negative integer")
        if not isinstance(chunk.payload, bytes):
            raise ValueError("chunk payload must be bytes")
        now_ms = int(time.time() * 1000) if received_at_ms is None else received_at_ms
        if isinstance(now_ms, bool) or not isinstance(now_ms, int) or now_ms < 0:
            raise ValueError("received_at_ms must be a non-negative integer")

        async with self._condition:
            if self._closed:
                raise RuntimeError("scheduler is closed")
            if chunk.stream_id in self._cancelled:
                self.metrics.rejected_cancelled += 1
                return False
            previous = self._last_sequence.get(chunk.stream_id, -1)
            if chunk.sequence <= previous:
                self.metrics.rejected_sequence += 1
                raise ValueError("chunk sequence must increase strictly per stream")

            aligned = self.clock.align(chunk.stream_id, chunk.timestamp_ms, now_ms)
            incoming = ScheduledChunk(chunk, priority, now_ms, aligned)

            if len(self._items) >= self.max_queue:
                candidates = [
                    (item.priority, item.enqueued_at_ms, index)
                    for index, item in enumerate(self._items)
                    if item.priority > priority
                    or (priority == StreamPriority.VIDEO and item.priority == StreamPriority.VIDEO)
                ]
                if candidates:
                    # Evict the lowest-priority (and then oldest) queued item.
                    evicted_priority, _, evicted_index = max(
                        candidates, key=lambda candidate: (candidate[0], -candidate[1])
                    )
                    del self._items[evicted_index]
                    if evicted_priority == StreamPriority.VIDEO:
                        self.metrics.evicted_video += 1
                        self.metrics.dropped_video += 1
                    elif evicted_priority == StreamPriority.BULK:
                        self.metrics.evicted_bulk += 1
                        self.metrics.dropped_bulk += 1
                elif priority == StreamPriority.VIDEO:
                    self.metrics.dropped_video += 1
                    self._last_sequence[chunk.stream_id] = chunk.sequence
                    return False
                elif priority == StreamPriority.BULK:
                    self.metrics.dropped_bulk += 1
                    self._last_sequence[chunk.stream_id] = chunk.sequence
                    return False
                else:
                    try:
                        await asyncio.wait_for(
                            self._condition.wait_for(
                                lambda: len(self._items) < self.max_queue
                                or self._closed
                                or chunk.stream_id in self._cancelled
                            ),
                            timeout=self.producer_wait_timeout,
                        )
                    except asyncio.TimeoutError:
                        raise TimeoutError("scheduler queue remained full")
                    if self._closed:
                        raise RuntimeError("scheduler is closed")
                    if chunk.stream_id in self._cancelled:
                        self.metrics.rejected_cancelled += 1
                        return False
                    # Condition.wait_for releases the lock. Another producer
                    # may have advanced this stream while we were waiting.
                    latest = self._last_sequence.get(chunk.stream_id, -1)
                    if chunk.sequence <= latest:
                        self.metrics.rejected_sequence += 1
                        raise ValueError("chunk sequence must increase strictly per stream")

            self._items.append(incoming)
            self._last_sequence[chunk.stream_id] = chunk.sequence
            self.metrics.accepted += 1
            self.metrics.max_queue_depth = max(self.metrics.max_queue_depth, len(self._items))
            self._condition.notify_all()
            return True

    async def receive(self) -> ScheduledChunk | None:
        async with self._condition:
            await self._condition.wait_for(lambda: bool(self._items) or self._closed)
            if not self._items:
                return None

            best_priority = min(item.priority for item in self._items)
            if (best_priority < StreamPriority.VIDEO
                    and self._high_priority_burst >= self.max_high_priority_burst):
                # Prevent an endless control/audio stream from starving video.
                candidates = [
                    (item.enqueued_at_ms, index)
                    for index, item in enumerate(self._items)
                    if item.priority == StreamPriority.VIDEO
                ]
                if candidates:
                    _, selected_index = min(candidates)
                    self._high_priority_burst = 0
                else:
                    selected_index = next(
                        i for i, item in enumerate(self._items)
                        if item.priority == best_priority
                    )
                    self._high_priority_burst += 1
            else:
                selected_index = next(
                    i for i, item in enumerate(self._items)
                    if item.priority == best_priority
                )
                self._high_priority_burst = (
                    self._high_priority_burst + 1
                    if best_priority < StreamPriority.VIDEO else 0
                )

            item = self._items[selected_index]
            del self._items[selected_index]
            self.metrics.delivered += 1
            self.metrics.queue_wait_ms_total += max(0, int(time.time() * 1000) - item.enqueued_at_ms)
            self._condition.notify_all()
            return item

    async def cancel_stream(self, stream_id: str) -> int:
        if not stream_id:
            raise ValueError("stream_id is required")
        async with self._condition:
            self._cancelled.add(stream_id)
            before = len(self._items)
            self._items = deque(item for item in self._items if item.chunk.stream_id != stream_id)
            removed = before - len(self._items)
            self.clock.forget(stream_id)
            self._condition.notify_all()
            return removed

    async def reset_stream(self, stream_id: str) -> None:
        """Explicitly reopen a cancelled stream with a fresh sequence epoch."""
        if not stream_id:
            raise ValueError("stream_id is required")
        async with self._condition:
            if self._closed:
                raise RuntimeError("scheduler is closed")
            self._cancelled.discard(stream_id)
            self._last_sequence.pop(stream_id, None)
            self.clock.forget(stream_id)
            self._condition.notify_all()

    async def close(self, *, drain: bool = False) -> None:
        async with self._condition:
            self._closed = True
            if not drain:
                self._items.clear()
            self._condition.notify_all()

    def snapshot(self) -> dict[str, int | float | bool]:
        return {
            **self.metrics.__dict__,
            "queue_depth": len(self._items),
            "max_queue": self.max_queue,
            "closed": self._closed,
            "mean_queue_wait_ms": (
                self.metrics.queue_wait_ms_total / self.metrics.delivered
                if self.metrics.delivered else 0.0
            ),
        }
