"""OpenAI-compatible model adapter for hosted or local endpoints (Qwen/vLLM/etc.)."""
from __future__ import annotations
import os
from .base import ModelRequest, ModelResponse

class OpenAICompatibleModel:
    provider = "openai-compatible"
    def __init__(self, base_url: str | None=None, api_key: str | None=None, model: str | None=None):
        self.base_url=(base_url or os.getenv("LAAP_MODEL_BASE_URL","http://localhost:8000/v1")).rstrip("/")
        self.api_key=api_key or os.getenv("LAAP_MODEL_API_KEY","")
        self.default_model=model or os.getenv("LAAP_MODEL_NAME","local-model")
    async def generate(self, request: ModelRequest) -> ModelResponse:
        try: import aiohttp
        except ImportError as exc: raise RuntimeError("aiohttp is required") from exc
        payload={"model":request.model or self.default_model,"messages":[]}
        if request.system: payload["messages"].append({"role":"system","content":request.system})
        payload["messages"].append({"role":"user","content":request.prompt})
        headers={"Authorization":f"Bearer {self.api_key}"} if self.api_key else {}
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{self.base_url}/chat/completions",json=payload,headers=headers,timeout=120) as resp:
                body=await resp.json(content_type=None)
                if resp.status >= 400: raise RuntimeError(f"model endpoint {resp.status}: {body}")
        text=body["choices"][0]["message"]["content"]
        usage=body.get("usage",{})
        return ModelResponse(text=text,model=payload["model"],provider=self.provider,usage=usage,raw=body)
