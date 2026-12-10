import pytest
from laap_math.models_gateway.mock import MockResearchModel
from laap_math.models_gateway.router import ModelRouter
from laap_math.models_gateway.base import ModelRequest
from laap_math.research_agent.loop import ResearchLoop,LoopConfig
from laap_math.research_agent.runtime import ResearchRun
from laap_math.tools.registry import ToolRegistry

@pytest.mark.asyncio
async def test_research_loop_is_bounded():
    loop=ResearchLoop(ModelRouter({"mock":MockResearchModel()}),ToolRegistry(),LoopConfig(max_steps=3))
    run=await loop.run(ResearchRun("r1","problem-1","find a proof"))
    assert len(run.steps)==3
    assert run.status.value=="SUCCEEDED"

@pytest.mark.asyncio
async def test_model_router_metadata_selection():
    result=await ModelRouter({"mock":MockResearchModel()}).generate(ModelRequest(task="research",prompt="test",metadata={"provider":"mock"}))
    assert result.provider=="mock"
