from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Protocol


@dataclass(frozen=True)
class ASRResult:
    text: str
    final: bool
    confidence: float
    language: str
    start_ms: int = 0
    end_ms: int = 0


@dataclass(frozen=True)
class TTSChunk:
    audio: bytes
    sample_rate: int
    channels: int = 1
    sequence: int = 0
    final: bool = False


class ASRProvider(Protocol):
    async def transcribe_stream(self, pcm_stream: AsyncIterator[bytes], *,
                                sample_rate: int, language: str | None = None) -> AsyncIterator[ASRResult]:
        ...


class TTSProvider(Protocol):
    async def synthesize_stream(self, text: str, *, voice: str,
                                language: str = "zh-CN",
                                sample_rate: int = 24000) -> AsyncIterator[TTSChunk]:
        ...


class MediaProviderRegistry:
    """Provider registry; adapters are explicit and observable."""

    def __init__(self):
        self.asr: dict[str, ASRProvider] = {}
        self.tts: dict[str, TTSProvider] = {}

    def register_asr(self, name: str, provider: ASRProvider):
        self.asr[name] = provider

    def register_tts(self, name: str, provider: TTSProvider):
        self.tts[name] = provider

    def capabilities(self) -> dict[str, list[str]]:
        return {"asr": sorted(self.asr), "tts": sorted(self.tts)}
