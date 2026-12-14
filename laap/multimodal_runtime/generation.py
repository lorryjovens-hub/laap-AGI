from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol

class GenerationKind(str, Enum):
    IMAGE="image"; VIDEO="video"; AVATAR="avatar"; SPATIAL="spatial"; DEVICE="device"

@dataclass(frozen=True)
class GenerationRequest:
    kind: GenerationKind
    prompt: str
    inputs: dict[str,Any]
    target: str="client"

@dataclass(frozen=True)
class GenerationArtifact:
    kind: GenerationKind
    status: str
    payload: dict[str,Any]
    provider: str

class GenerationProvider(Protocol):
    async def generate(self, request:GenerationRequest)->GenerationArtifact: ...

class GenerationRegistry:
    def __init__(self): self.providers:dict[GenerationKind,GenerationProvider]={}
    def register(self,kind:GenerationKind,provider:GenerationProvider): self.providers[kind]=provider
    async def generate(self,request:GenerationRequest)->GenerationArtifact:
        provider=self.providers.get(request.kind)
        if not provider: return GenerationArtifact(request.kind,"adapter_required",{"request":request.__dict__},"unconfigured")
        return await provider.generate(request)
