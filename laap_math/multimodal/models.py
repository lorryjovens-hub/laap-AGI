from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class OutputModality(str, Enum):
    TEXT = "text"
    SPEECH = "speech"
    IMAGE = "image"
    VIDEO = "video"
    UI_STATE = "ui_state"
    STRUCTURED = "structured"


@dataclass(frozen=True)
class OutputRequest:
    request_id: str
    life_id: str
    modalities: tuple[OutputModality, ...]
    content: Any
    locale: str = "zh-CN"
    voice: str | None = None
    style: str | None = None
    target: str = "user"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OutputArtifact:
    artifact_id: str
    modality: OutputModality
    mime_type: str
    status: str
    content: Any
    digest: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OutputEnvelope:
    request_id: str
    life_id: str
    artifacts: tuple[OutputArtifact, ...]
    policy: dict[str, Any]
    digest: str
