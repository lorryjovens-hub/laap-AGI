from __future__ import annotations

from .ir import AudioNode, AudioNodeKind, MotionKind, MotionSpec, UINode, UINodeKind


def agent_presence_program(state: dict) -> dict:
    """Small deterministic UI program for the living client shell."""
    phase = state.get("phase", "WAKE")
    energy = float(state.get("energy", 1.0))
    arousal = float(state.get("arousal", 0.2))
    return {
        "version": "laap.program.agent-presence.v1",
        "nodes": [
            {"id": "root", "kind": UINodeKind.ROOT.value, "children": ["avatar", "state", "goal"]},
            {"id": "avatar", "kind": UINodeKind.AVATAR.value,
             "props": {"phase": phase, "arousal": arousal}},
            {"id": "state", "kind": UINodeKind.METRIC.value,
             "props": {"energy": energy, "phase": phase}},
            {"id": "goal", "kind": UINodeKind.TEXT.value,
             "props": {"text": state.get("active_goal") or "Listening"}},
        ],
        "motion": [
            {"id": "presence-pulse", "kind": MotionKind.PULSE.value, "target": "avatar",
             "duration_ms": 1200, "easing": "ease-in-out", "loop": "infinite"},
        ],
    }


def research_result_program(result: dict) -> dict:
    return {
        "version": "laap.program.research-result.v1",
        "nodes": [
            {"id": "result", "kind": UINodeKind.CARD.value,
             "props": {"title": result.get("title", "Research Result"),
                       "status": result.get("status", "unknown")}},
            {"id": "evidence", "kind": UINodeKind.TIMELINE.value,
             "props": {"events": result.get("events", [])}},
        ],
        "motion": [
            {"id": "result-enter", "kind": MotionKind.SLIDE.value, "target": "result",
             "duration_ms": 420, "keyframes": [{"opacity": 0, "transform": "translateY(14px)"},
                                               {"opacity": 1, "transform": "translateY(0)"}]},
        ],
    }
