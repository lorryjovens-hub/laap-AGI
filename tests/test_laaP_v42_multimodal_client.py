import asyncio

from laap.multimodal_runtime.compiler import OutputCompiler
from laap.multimodal_runtime.contracts import (
    AnimationProgram, AudioProgram, InputFrame, InputModality, UIProgram,
)
from laap.multimodal_runtime.session import DuplexSession, SessionState


def test_compiler_produces_deterministic_ir():
    compiler = OutputCompiler()
    ui = UIProgram(
        root={"kind": "root"},
        nodes=({"id": "root", "kind": "root", "children": ("text",)},
               {"id": "text", "kind": "text", "props": {"text": "hello"}}),
    )
    animation = AnimationProgram(timeline=({"target": "text", "kind": "fade"},))
    audio = AudioProgram(graph=({"id": "osc", "kind": "oscillator", "params": {"frequency": 440}},))
    a = compiler.compile_output(text="hello", ui=ui, animation=animation, audio=audio)
    b = compiler.compile_output(text="hello", ui=ui, animation=animation, audio=audio)
    assert a["digest"] == b["digest"]
    assert {x["kind"] for x in a["artifacts"]} == {"text", "ui", "animation", "audio"}


def test_duplex_session_supports_interrupt_and_backpressure():
    async def run():
        session = DuplexSession(queue_limit=4)
        await session.open()
        await session.ingest(InputFrame(InputModality.TEXT, "hello"))
        await session.interrupt("barge-in")
        events = [await session.next_event() for _ in range(3)]
        assert events[0]["event"] == "session.start"
        assert events[1]["event"] == "input"
        assert events[2]["event"] == "interrupt"
        assert session.state == SessionState.INTERRUPTED
    asyncio.run(run())
