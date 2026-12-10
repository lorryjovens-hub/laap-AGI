from __future__ import annotations
from collections.abc import Mapping
from .base import ModelRequest, ModelResponse, ResearchModel

class ModelRouter:
    def __init__(self, providers: Mapping[str, ResearchModel]) -> None:
        self.providers = dict(providers)
    async def generate(self, request: ModelRequest) -> ModelResponse:
        if not self.providers: raise RuntimeError("No research model providers are configured")
        preferred = request.metadata.get("provider")
        if preferred in self.providers: return await self.providers[preferred].generate(request)
        return await next(iter(self.providers.values())).generate(request)
