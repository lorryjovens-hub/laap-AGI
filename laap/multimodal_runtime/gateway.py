from __future__ import annotations

import json
from typing import Any, Awaitable, Callable

from .contracts import InputFrame, InputModality, OutputFrame, OutputModality
from .programs import agent_presence_program
from .session import DuplexSession


class DigitalLifeDuplexGateway:
    """Semantic full-duplex gateway between a digital-life client and LAAP.

    Media capture/playback remains at the client edge. The gateway carries
    semantic input events, cognition state, compiled UI/motion/audio programs,
    and provider-neutral TTS/ASR events.
    """

    def __init__(self, research_store=None):
        self.research_store = research_store
        self.sessions: dict[str, DuplexSession] = {}

    async def connect(self, life_id: str) -> DuplexSession:
        session = DuplexSession()
        self.sessions[session.session_id] = session
        await session.open()
        if self.research_store:
            life = self.research_store.get_digital_life(life_id) or self.research_store.load_digital_life(life_id)
            if life:
                await session.output(OutputFrame(
                    OutputModality.UI,
                    agent_presence_program(life.status().get("state", life.status())),
                    "system",
                    metadata={"compiled": True, "life_id": life_id},
                ))
        return session

    async def handle_input(self, life_id: str, session: DuplexSession, message: dict[str, Any]):
        modality = InputModality(message.get("modality", "text"))
        frame = InputFrame(
            modality=modality,
            payload=message.get("payload"),
            source=message.get("source", "client"),
            sequence=int(message.get("sequence", 0)),
            correlation_id=message.get("correlation_id") or "",
            metadata=message.get("metadata", {}),
        )
        await session.ingest(frame)

        if self.research_store and modality in {InputModality.TEXT, InputModality.MICROPHONE, InputModality.CAMERA}:
            payload = {
                "signal_id": frame.correlation_id,
                "type": modality.value,
                "source": frame.source,
                "content": frame.payload,
                "metadata": frame.metadata,
                "confidence": float(frame.metadata.get("confidence", 0.8)),
            }
            try:
                self.research_store.ingest_life_signal(life_id, payload)
            except Exception:
                pass

        # Semantic acknowledgement. Natural-language generation and media
        # synthesis remain injectable providers, never hard-coded into transport.
        await session.output(OutputFrame(
            OutputModality.STRUCTURED,
            {"accepted": True, "modality": modality.value, "correlation_id": frame.correlation_id},
            frame.correlation_id,
            metadata={"transport": "semantic"},
        ))

    async def disconnect(self, session: DuplexSession):
        await session.close()
        self.sessions.pop(session.session_id, None)
