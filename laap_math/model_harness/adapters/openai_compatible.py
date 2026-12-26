from __future__ import annotations
from typing import Awaitable, Callable
from ..models import ModelRequest, ModelResponse

class OpenAICompatibleMathAdapter:
    def __init__(self, model_id: str, generate: Callable[[ModelRequest], Awaitable[ModelResponse]]) -> None:
        self.model_id=model_id; self._generate=generate
    async def generate(self, request: ModelRequest) -> ModelResponse:
        response=await self._generate(request)
        if response.model_id != self.model_id:
            return ModelResponse(self.model_id,response.text,response.latency_ms,response.input_tokens,response.output_tokens,response.metadata)
        return response
