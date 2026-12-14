from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .contracts import AnimationProgram, AudioProgram, SceneProgram, UIProgram, digest_payload


class OutputCompiler:
    """Compiles declarative agent output into deterministic client IR.

    The compiler never executes arbitrary code. The client receives data-only IR
    that its trusted runtime maps to DOM/WebGL/Web Audio/Web Animations APIs.
    """

    def compile_ui(self, program: UIProgram) -> dict[str, Any]:
        return self._bundle("ui", program.version, asdict(program))

    def compile_animation(self, program: AnimationProgram) -> dict[str, Any]:
        return self._bundle("animation", program.version, asdict(program))

    def compile_audio(self, program: AudioProgram) -> dict[str, Any]:
        return self._bundle("audio", program.version, asdict(program))

    def compile_scene(self, program: SceneProgram) -> dict[str, Any]:
        return self._bundle("scene", program.version, asdict(program))

    def compile_output(self, *, text: str | None = None, ui: UIProgram | None = None,
                       animation: AnimationProgram | None = None,
                       audio: AudioProgram | None = None,
                       scene: SceneProgram | None = None,
                       structured: Any = None) -> dict[str, Any]:
        artifacts: list[dict[str, Any]] = []
        if text is not None:
            artifacts.append({"kind": "text", "version": "laap.text.v1", "payload": text,
                              "digest": digest_payload(text)})
        if ui:
            artifacts.append(self.compile_ui(ui))
        if animation:
            artifacts.append(self.compile_animation(animation))
        if audio:
            artifacts.append(self.compile_audio(audio))
        if scene:
            artifacts.append(self.compile_scene(scene))
        if structured is not None:
            artifacts.append({"kind": "structured", "version": "laap.structured.v1",
                              "payload": structured, "digest": digest_payload(structured)})
        return {"version": "laap.output.v2", "artifacts": artifacts,
                "digest": digest_payload(artifacts)}

    @staticmethod
    def _bundle(kind: str, version: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"kind": kind, "version": version, "payload": payload,
                "digest": digest_payload(payload)}
