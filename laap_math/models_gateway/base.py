from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Protocol

@dataclass(frozen=True)
class ModelRequest:
    task: str
    prompt: str
    system: str | None = None
    model: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class ModelResponse:
    text: str
    model: str
    provider: str
    usage: dict[str, Any] = field(default_factory=dict)
    raw: Any = None

class ResearchModel(Protocol):
    provider: str
    async def generate(self, request: ModelRequest) -> ModelResponse: ...
