from __future__ import annotations
from dataclasses import dataclass,field
from typing import Any,AsyncIterator,Protocol
import asyncio,time

@dataclass(frozen=True)
class StreamChunk:
    stream_id:str
    sequence:int
    timestamp_ms:int
    payload:bytes
    final:bool=False
    metadata:dict[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class TranscriptEvent:
    stream_id:str
    sequence:int
    text:str
    final:bool
    confidence:float
    start_ms:int
    end_ms:int

class StreamingASR(Protocol):
    async def transcribe(self,chunks:AsyncIterator[StreamChunk],language:str="zh-CN")->AsyncIterator[TranscriptEvent]: ...
class StreamingTTS(Protocol):
    async def synthesize(self,text_stream:AsyncIterator[str],voice:str,language:str="zh-CN")->AsyncIterator[StreamChunk]: ...

class CancellationToken:
    def __init__(self): self._event=asyncio.Event()
    def cancel(self): self._event.set()
    @property
    def cancelled(self): return self._event.is_set()
    async def wait(self): await self._event.wait()

@dataclass
class StreamController:
    max_queue:int=128
    token:CancellationToken=field(default_factory=CancellationToken)
    dropped:int=0
    def __post_init__(self): self.queue=asyncio.Queue(maxsize=self.max_queue)
    async def push(self,chunk:StreamChunk):
        if self.token.cancelled:return
        try:self.queue.put_nowait(chunk)
        except asyncio.QueueFull:
            self.dropped+=1
            # newest data wins for realtime media
            try:self.queue.get_nowait()
            except asyncio.QueueEmpty:return
            self.queue.put_nowait(chunk)
    async def pop(self)->StreamChunk:return await self.queue.get()
    def cancel(self):self.token.cancel()
