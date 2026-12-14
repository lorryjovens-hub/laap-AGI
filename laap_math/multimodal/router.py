from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Protocol

from .models import OutputArtifact, OutputModality, OutputRequest, OutputEnvelope


@dataclass(frozen=True)
class OutputPolicy:
    allowed_modalities: tuple[OutputModality, ...] = tuple(OutputModality)
    max_artifacts: int = 8
    external_side_effects: bool = False

    def validate(self, request: OutputRequest) -> None:
        if not request.modalities:
            raise ValueError("at least one output modality is required")
        if len(request.modalities) > self.max_artifacts:
            raise ValueError("output modality count exceeds policy")
        disallowed = set(request.modalities) - set(self.allowed_modalities)
        if disallowed:
            raise PermissionError(f"modalities not allowed: {sorted(x.value for x in disallowed)}")
        if self.external_side_effects:
            raise PermissionError("multimodal output cannot enable external side effects")


class OutputRenderer(Protocol):
    modality: OutputModality

    def render(self, request: OutputRequest) -> OutputArtifact:
        ...


class MultimodalOutputRouter:
    def __init__(self, renderers: list[OutputRenderer] | None = None, policy: OutputPolicy | None = None):
        self.policy = policy or OutputPolicy()
        self.renderers = {renderer.modality: renderer for renderer in (renderers or [])}

    def register(self, renderer: OutputRenderer) -> None:
        self.renderers[renderer.modality] = renderer

    def capabilities(self) -> dict[str, dict[str, object]]:
        return {modality.value: {"registered": modality in self.renderers, "status": "ready" if modality in self.renderers else "unavailable", "provider": getattr(self.renderers.get(modality), "provider", None)} for modality in OutputModality}

    def render(self, request: OutputRequest) -> OutputEnvelope:
        self.policy.validate(request)
        missing = [m.value for m in request.modalities if m not in self.renderers]
        if missing:
            raise LookupError(f"no renderer registered for: {missing}")
        artifacts = tuple(self.renderers[m].render(request) for m in request.modalities)
        payload = [
            {"artifact_id": a.artifact_id, "modality": a.modality.value, "digest": a.digest}
            for a in artifacts
        ]
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return OutputEnvelope(request.request_id, request.life_id, artifacts,
                              {"external_side_effects": False, "modalities": [m.value for m in request.modalities]},
                              digest)
