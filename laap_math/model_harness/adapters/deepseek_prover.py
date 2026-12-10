from __future__ import annotations
from typing import Awaitable, Callable
from ..models import MathTaskType, ModelRequest, ModelResponse

class DeepSeekProverAdapter:
    MODEL_ID="deepseek-prover"
    def __init__(self, generate: Callable[[ModelRequest], Awaitable[ModelResponse]]) -> None: self._generate=generate
    async def generate(self, request: ModelRequest) -> ModelResponse:
        if request.task_type not in {MathTaskType.PROOF_SEARCH,MathTaskType.PROOF_REPAIR,MathTaskType.FORMALIZATION}:
            raise ValueError("DeepSeek-Prover adapter only accepts proof/formalization tasks")
        return await self._generate(request)
