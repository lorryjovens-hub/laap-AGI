from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from laap.contracts import (
    ContractRegistry,
    EventEnvelope,
    build_default_registry,
    observation_event_to_envelope,
)
from laap.nexus_runtime.adapters import MultimodalObservationAdapter
from laap.nexus_runtime.runtime import UnifiedNexusRuntime
from laap.realtime_cognition.models import DecisionContext
from .perception import (
    FusedObservation,
    MultimodalPerception,
    PerceptionFrame,
)


@dataclass(frozen=True)
class RealtimeMediaCycle:
    session_id: str
    sequence: int
    fused_observation: FusedObservation
    envelope: EventEnvelope
    cognitive_result: Any | None
    accepted_at: float


@dataclass
class RealtimeMediaIntelligence:
    """Bounded media-to-NEXUS bridge.

    Raw frame/audio/screen payloads are never forwarded into the semantic
    observation or event envelope. Only allow-listed entities, relations,
    event labels and opaque artifact references cross the boundary.
    """

    nexus: UnifiedNexusRuntime | None = None
    perception: MultimodalPerception = field(default_factory=MultimodalPerception)
    adapter: MultimodalObservationAdapter = field(default_factory=MultimodalObservationAdapter)
    registry: ContractRegistry = field(default_factory=build_default_registry)
    max_frames: int = 64
    max_skew_seconds: float = 2.0
    _last_sequence: dict[str, int] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if isinstance(self.max_frames, bool) or not isinstance(self.max_frames, int) or self.max_frames < 1:
            raise ValueError("max_frames must be a positive integer")
        if (isinstance(self.max_skew_seconds, bool)
                or not math.isfinite(self.max_skew_seconds) or self.max_skew_seconds < 0):
            raise ValueError("max_skew_seconds must be finite and non-negative")

    @staticmethod
    def _semantic_frame(frame: PerceptionFrame) -> PerceptionFrame:
        if not math.isfinite(frame.timestamp) or frame.timestamp < 0:
            raise ValueError("frame timestamp must be finite and non-negative")
        if (isinstance(frame.confidence, bool)
                or not isinstance(frame.confidence, (int, float))
                or not math.isfinite(float(frame.confidence))
                or not 0.0 <= float(frame.confidence) <= 1.0):
            raise ValueError("frame confidence must be finite and in [0, 1]")
        if not isinstance(frame.source, str) or not frame.source.strip():
            raise ValueError("frame source is required")

        def sanitize(value: Any, *, depth: int = 0) -> Any:
            if depth > 8:
                return None
            if value is None or isinstance(value, (bool, int)):
                return value
            if isinstance(value, float):
                return value if math.isfinite(value) else None
            if isinstance(value, str):
                return value[:2048]
            if isinstance(value, list):
                return [item for item in
                        (sanitize(x, depth=depth + 1) for x in value[:256])
                        if item is not None]
            if isinstance(value, dict):
                cleaned = {}
                blocked = ("raw", "frame_bytes", "audio_bytes", "video_bytes",
                           "image_bytes", "base64", "blob", "embedding", "payload",
                           "content", "binary")
                for key, item in list(value.items())[:256]:
                    if not isinstance(key, str) or any(token in key.lower() for token in blocked):
                        continue
                    cleaned[key[:128]] = sanitize(item, depth=depth + 1)
                return cleaned
            # bytes, tensors and provider objects stay outside the semantic event plane.
            return None

        content = frame.content if isinstance(frame.content, dict) else {}
        entities = content.get("entities", [])
        relations = content.get("relations", [])
        events = content.get("events", [])
        if not isinstance(entities, list) or not all(isinstance(x, dict) for x in entities):
            raise ValueError("semantic entities must be a list of objects")
        if not isinstance(relations, list) or not all(isinstance(x, dict) for x in relations):
            raise ValueError("semantic relations must be a list of objects")
        if not isinstance(events, list) or not all(isinstance(x, dict) for x in events):
            raise ValueError("semantic events must be a list of objects")
        entities = sanitize(entities)
        relations = sanitize(relations)
        events = sanitize(events)

        metadata = frame.metadata if isinstance(frame.metadata, dict) else {}
        safe_metadata = {
            key: metadata[key]
            for key in ("artifact_ref", "track_id", "source_sequence")
            if key in metadata and isinstance(metadata[key], (str, int))
        }
        return PerceptionFrame(
            modality=frame.modality,
            content={
                "entities": entities,
                "relations": relations,
                "events": events,
            },
            timestamp=float(frame.timestamp),
            source=frame.source,
            confidence=float(frame.confidence),
            metadata=safe_metadata,
        )

    def process(
        self,
        *,
        session_id: str,
        frames: list[PerceptionFrame],
        now: float,
        context: DecisionContext | None = None,
        sequence: int | None = None,
        prediction_horizon_seconds: float | None = None,
        trajectory_id: str | None = None,
    ) -> RealtimeMediaCycle:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        if not frames:
            raise ValueError("at least one perception frame is required")
        if len(frames) > self.max_frames:
            raise ValueError(f"frame batch exceeds max_frames={self.max_frames}")
        if isinstance(now, bool) or not isinstance(now, (int, float)) or not math.isfinite(now) or now < 0:
            raise ValueError("now must be finite and non-negative")
        if self.nexus is not None and context is None:
            raise ValueError("DecisionContext is required when NEXUS runtime is configured")
        if context is not None:
            context.validate()

        semantic_frames = [self._semantic_frame(frame) for frame in frames]
        timestamps = [frame.timestamp for frame in semantic_frames]
        if max(timestamps) - min(timestamps) > self.max_skew_seconds:
            raise ValueError("frame batch exceeds configured temporal alignment window")
        if now < max(timestamps):
            raise ValueError("now cannot precede the newest media frame")

        previous = self._last_sequence.get(session_id, -1)
        selected_sequence = previous + 1 if sequence is None else sequence
        if (isinstance(selected_sequence, bool) or not isinstance(selected_sequence, int)
                or selected_sequence <= previous):
            raise ValueError("sequence must be a strictly increasing integer per session")

        # The fusion engine receives semantic projections, never raw frame bytes.
        fused = self.perception.fuse(semantic_frames)
        source_id = f"media-session:{session_id}"
        observation = self.adapter.to_event(
            fused, source_id=source_id, sequence=selected_sequence
        )
        envelope = observation_event_to_envelope(
            observation,
            correlation_id=f"media-cycle:{session_id}:{selected_sequence}",
            emitted_at=now,
            trace_id=f"media-trace:{session_id}:{selected_sequence}",
            subject_id=session_id,
        )
        self.registry.validate(envelope)

        cognitive_result = None
        if self.nexus is not None:
            cognitive_result = self.nexus.cycle(
                observation,
                context,
                now=now,
                prediction_horizon_seconds=prediction_horizon_seconds,
                trajectory_id=trajectory_id,
            )

        # Commit sequence only after validation and the downstream cognitive
        # cycle have succeeded, so rejected batches can be retried safely.
        self._last_sequence[session_id] = selected_sequence
        return RealtimeMediaCycle(
            session_id=session_id,
            sequence=selected_sequence,
            fused_observation=fused,
            envelope=envelope,
            cognitive_result=cognitive_result,
            accepted_at=now,
        )
