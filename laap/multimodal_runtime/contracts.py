from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class InputModality(str, Enum):
    TEXT = "text"
    MICROPHONE = "microphone"
    CAMERA = "camera"
    SCREEN = "screen"
    TOUCH = "touch"
    SENSOR = "sensor"
    SYSTEM = "system"


class OutputModality(str, Enum):
    TEXT = "text"
    SPEECH = "speech"
    ANIMATION = "animation"
    IMAGE = "image"
    VIDEO = "video"
    UI = "ui"
    AUDIO = "audio"
    STRUCTURED = "structured"


class StreamEvent(str, Enum):
    SESSION_START = "session.start"
    INPUT = "input"
    ASR_PARTIAL = "asr.partial"
    ASR_FINAL = "asr.final"
    COGNITION = "cognition"
    OUTPUT = "output"
    TTS_START = "tts.start"
    TTS_CHUNK = "tts.chunk"
    TTS_END = "tts.end"
    INTERRUPT = "interrupt"
    STATE = "state"
    ERROR = "error"
    SESSION_END = "session.end"


@dataclass(frozen=True)
class InputFrame:
    modality: InputModality
    payload: Any
    source: str = "client"
    timestamp: float = field(default_factory=time.time)
    sequence: int = 0
    correlation_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OutputFrame:
    modality: OutputModality
    payload: Any
    correlation_id: str
    sequence: int = 0
    interruptible: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class UIProgram:
    version: str = "laap.ui.v1"
    root: dict[str, Any] = field(default_factory=dict)
    nodes: tuple[dict[str, Any], ...] = ()
    bindings: tuple[dict[str, Any], ...] = ()
    transitions: tuple[dict[str, Any], ...] = ()
    assets: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class AnimationProgram:
    version: str = "laap.motion.v1"
    timeline: tuple[dict[str, Any], ...] = ()
    loops: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class AudioProgram:
    version: str = "laap.audio.v1"
    graph: tuple[dict[str, Any], ...] = ()
    transport: dict[str, Any] = field(default_factory=lambda: {"tempo": 60, "loop": False})


@dataclass(frozen=True)
class SceneProgram:
    version: str = "laap.scene.v1"
    entities: tuple[dict[str, Any], ...] = ()
    cameras: tuple[dict[str, Any], ...] = ()
    lights: tuple[dict[str, Any], ...] = ()
    environment: dict[str, Any] = field(default_factory=dict)


def digest_payload(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()
