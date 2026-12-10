import pytest
from laap_math.research_agent.events import MemoryResearchEventStore, ResearchEvent
from laap_math.research_agent.state import RunStatus, transition
from laap_math.tools.registry import ToolRegistry
from laap_math.tools.base import ToolContext, ToolResult
from laap_math.verification.gateway import VerificationGateway
from laap_math.verification.models import VerificationStatus


def test_run_state_machine():
    assert transition(RunStatus.CREATED, RunStatus.RUNNING) == RunStatus.RUNNING
    with pytest.raises(ValueError): transition(RunStatus.SUCCEEDED, RunStatus.RUNNING)

def test_event_sequence_is_append_only():
    s=MemoryResearchEventStore(); s.append(ResearchEvent("r",1,"RUN_CREATED"))
    with pytest.raises(ValueError): s.append(ResearchEvent("r",3,"BAD"))

@pytest.mark.asyncio
async def test_tool_permission_boundary():
    class T:
        name="search"; permission="network.search"
        async def execute(self, arguments, context): return ToolResult(self.name,True,arguments)
    reg=ToolRegistry({"search":T()})
    denied=await reg.execute("search",{},ToolContext("r"))
    assert not denied.ok
    allowed=await reg.execute("search",{"q":"prime"},ToolContext("r",frozenset({"network.search"})))
    assert allowed.ok

@pytest.mark.asyncio
async def test_verification_unknown_checker_is_not_verified():
    r=await VerificationGateway().verify("lean","theorem foo : True := by trivial")
    assert r.status == VerificationStatus.UNSUPPORTED
