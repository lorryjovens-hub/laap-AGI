from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from .models import OutputArtifact, OutputModality, OutputRequest


def _artifact(request: OutputRequest, modality: OutputModality, mime: str, content: Any, status="prepared", **metadata):
    raw = json.dumps(content, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode()
    digest = hashlib.sha256(raw).hexdigest()
    return OutputArtifact(f"{request.request_id}:{modality.value}", modality, mime, status, content, digest, metadata)


class TextRenderer:
    modality = OutputModality.TEXT
    def render(self, request):
        return _artifact(request, self.modality, "text/plain; charset=utf-8", str(request.content))


class SpeechRenderer:
    modality = OutputModality.SPEECH
    def render(self, request):
        text = request.content if isinstance(request.content, str) else json.dumps(request.content, ensure_ascii=False, default=str)
        return _artifact(request, self.modality, "audio/pcm", {"text": text, "voice": request.voice, "locale": request.locale},
                         "prepared", provider="tts-adapter", synthesis_required=True)


class ImageRenderer:
    modality = OutputModality.IMAGE
    def render(self, request):
        return _artifact(request, self.modality, "image/png", {"prompt": str(request.content), "style": request.style},
                         "prepared", provider="image-adapter", generation_required=True)


class VideoRenderer:
    modality = OutputModality.VIDEO
    def render(self, request):
        return _artifact(request, self.modality, "video/mp4", {"prompt": str(request.content), "style": request.style},
                         "prepared", provider="video-adapter", generation_required=True)


class UIStateRenderer:
    modality = OutputModality.UI_STATE
    def render(self, request):
        payload = request.content if isinstance(request.content, dict) else {"message": str(request.content)}
        return _artifact(request, self.modality, "application/json", payload, "ready",
                         schema="laap.ui_state.v1")


class StructuredRenderer:
    modality = OutputModality.STRUCTURED
    def render(self, request):
        return _artifact(request, self.modality, "application/json", request.content, "ready",
                         schema="laap.structured_output.v1")
