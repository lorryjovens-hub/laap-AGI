from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Any, Awaitable, Callable

from .contracts import InputFrame, InputModality, OutputFrame, OutputModality, StreamEvent


class SessionState(str, Enum):
    CREATED = "created"
    CONNECTED = "connected"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    INTERRUPTED = "interrupted"
    CLOSED = "closed"


@dataclass
class DuplexSession:
    """Full-duplex semantic session.

    Raw media stays on the client/media edge. The server transports semantic
    events and compiled output programs, avoiding needless audio/video copies.
    """

    session_id: str = ""
    state: SessionState = SessionState.CREATED
    sequence: int = 0
    queue_limit: int = 256

    def __post_init__(self):
        self.session_id = self.session_id or f"session:{uuid.uuid4().hex}"
        self._queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=self.queue_limit)
        self._closed = False

    async def open(self):
        self.state = SessionState.CONNECTED
        await self.emit(StreamEvent.SESSION_START, {"session_id": self.session_id})

    async def ingest(self, frame: InputFrame):
        if self._closed:
            raise RuntimeError("session is closed")
        self.state = SessionState.LISTENING if frame.modality == InputModality.MICROPHONE else self.state
        await self.emit(StreamEvent.INPUT, {
            "modality": frame.modality.value,
            "payload": frame.payload,
            "source": frame.source,
            "correlation_id": frame.correlation_id,
            "metadata": frame.metadata,
        })

    async def output(self, frame: OutputFrame):
        if self._closed:
            raise RuntimeError("session is closed")
        if frame.modality == OutputModality.SPEECH:
            self.state = SessionState.SPEAKING
        elif frame.modality in {OutputModality.UI, OutputModality.ANIMATION, OutputModality.AUDIO}:
            self.state = SessionState.THINKING
        await self.emit(StreamEvent.OUTPUT, {
            "modality": frame.modality.value,
            "payload": frame.payload,
            "correlation_id": frame.correlation_id,
            "sequence": frame.sequence,
            "interruptible": frame.interruptible,
            "metadata": frame.metadata,
        })

    async def interrupt(self, reason: str = "user"):
        self.state = SessionState.INTERRUPTED
        await self.emit(StreamEvent.INTERRUPT, {"reason": reason})

    async def close(self):
        self._closed = True
        self.state = SessionState.CLOSED
        await self.emit(StreamEvent.SESSION_END, {"session_id": self.session_id})

    async def emit(self, event: StreamEvent, payload: dict[str, Any]):
        self.sequence += 1
        envelope = {
            "event": event.value,
            "session_id": self.session_id,
            "sequence": self.sequence,
            "timestamp": time.time(),
            "payload": payload,
        }
        try:
            self._queue.put_nowait(envelope)
        except asyncio.QueueFull:
            # Backpressure: retain control/state events, drop only redundant media-adjacent events.
            if event not in {StreamEvent.STATE, StreamEvent.ERROR, StreamEvent.INTERRUPT}:
                return
            await self._queue.put(envelope)

    async def next_event(self) -> dict[str, Any]:
        return await self._queue.get()
