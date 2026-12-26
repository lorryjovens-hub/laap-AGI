"""Anthropic adapter using the official SDK when installed; imports remain optional."""
from __future__ import annotations
import os
from .base import ModelRequest, ModelResponse
class AnthropicModel:
    provider="anthropic"
    def __init__(self, model: str="claude-sonnet-4-5"):
        self.model=model
    async def generate(self, request: ModelRequest)->ModelResponse:
        try: from anthropic import AsyncAnthropic
        except ImportError as exc: raise RuntimeError("Install laap[anthropic] to use AnthropicModel") from exc
        client=AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        result=await client.messages.create(model=request.model or self.model,max_tokens=4096,system=request.system or "",messages=[{"role":"user","content":request.prompt}])
        text="".join(getattr(block,"text","") for block in result.content)
        return ModelResponse(text=text,model=result.model,provider=self.provider,usage={"input_tokens":result.usage.input_tokens,"output_tokens":result.usage.output_tokens})
