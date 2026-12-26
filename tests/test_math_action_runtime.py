import pytest
from laap_math.actions import ActionKind, ActionPlanner
from laap_math.tools.python import ArithmeticTool
from laap_math.tools.base import ToolContext

def test_action_planner_is_data_only():
    action=ActionPlanner().parse('{"action":"CALCULATE","arguments":{"expression":"2*(3+4)"}}')
    assert action.kind==ActionKind.CALCULATE
    assert action.arguments["expression"]=="2*(3+4)"

@pytest.mark.asyncio
async def test_arithmetic_tool_whitelist():
    tool=ArithmeticTool()
    ok=await tool.execute({"expression":"2*(3+4)"},ToolContext("r",frozenset({"compute"})))
    assert ok.ok and ok.output==14
    bad=await tool.execute({"expression":"__import__(\"os\").getcwd()"},ToolContext("r",frozenset({"compute"})))
    assert not bad.ok

def test_replay_import():
    from laap_math.research_agent.replay import ResearchReplay
    assert ResearchReplay is not None
