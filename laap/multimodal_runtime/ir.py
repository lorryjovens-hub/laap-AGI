from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class UINodeKind(str, Enum):
    ROOT = "root"
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AVATAR = "avatar"
    CARD = "card"
    PANEL = "panel"
    BUTTON = "button"
    INPUT = "input"
    METRIC = "metric"
    TIMELINE = "timeline"
    GRAPH = "graph"
    CANVAS = "canvas"
    SPATIAL = "spatial"
    PROGRESS = "progress"
    CUSTOM = "custom"


class MotionKind(str, Enum):
    FADE = "fade"
    SLIDE = "slide"
    SPRING = "spring"
    MORPH = "morph"
    PULSE = "pulse"
    TYPEWRITER = "typewriter"
    PARTICLE = "particle"
    ORBIT = "orbit"
    CAMERA = "camera"
    LIP_SYNC = "lip_sync"


class AudioNodeKind(str, Enum):
    OSCILLATOR = "oscillator"
    SAMPLE = "sample"
    NOISE = "noise"
    GAIN = "gain"
    FILTER = "filter"
    DELAY = "delay"
    PANNER = "panner"
    ENVELOPE = "envelope"
    TTS = "tts"


@dataclass(frozen=True)
class UINode:
    id: str
    kind: UINodeKind
    props: dict[str, Any] = None
    children: tuple[str, ...] = ()
    style: dict[str, Any] = None
    bindings: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class MotionSpec:
    id: str
    kind: MotionKind
    target: str
    keyframes: tuple[dict[str, Any], ...] = ()
    duration_ms: int = 300
    easing: str = "ease-out"
    delay_ms: int = 0
    loop: int | str = 0


@dataclass(frozen=True)
class AudioNode:
    id: str
    kind: AudioNodeKind
    inputs: tuple[str, ...] = ()
    params: dict[str, Any] = None


@dataclass(frozen=True)
class CompiledProgram:
    version: str
    ui: tuple[UINode, ...] = ()
    motion: tuple[MotionSpec, ...] = ()
    audio: tuple[AudioNode, ...] = ()
    data: dict[str, Any] = None
