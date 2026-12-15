"""OpenAI adapter using the official SDK when installed; imports remain optional."""
from __future__ import annotations
import os
from .base import ModelRequest, ModelResponse
class OpenAIModel:
    provider="openai"
    def __init__(self, model: str="gpt-5.1"):
        self.model=model
    async def generate(self, request: ModelRequest)->ModelResponse:
        try: from openai import AsyncOpenAI
        except ImportError as exc: raise RuntimeError("Install laap[openai] to use OpenAIModel") from exc
        client=AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
        messages=[]
        if request.system: messages.append({"role":"system","content":request.system})
        messages.append({"role":"user","content":request.prompt})
        result=await client.chat.completions.create(model=request.model or self.model,messages=messages)
        return ModelResponse(text=result.choices[0].message.content or "",model=result.model,provider=self.provider,usage=result.usage.model_dump() if result.usage else {})
