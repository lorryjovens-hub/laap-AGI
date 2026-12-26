import asyncio
import pytest
from laap_math.models_gateway.base import ModelResponse
from laap_math.research_agent.runtime_v21 import AgentOutputParser, ResearchAgentRuntime
from laap_math.research_lab import ResearchAgentRole, ResearchTask
from laap_math.tools.registry import ToolRegistry

def test_parser_rejects_non_json():
    with pytest.raises(ValueError): AgentOutputParser.parse("not json")

def test_parser_validates_confidence():
    with pytest.raises(ValueError): AgentOutputParser.parse('{"summary":"x","confidence":2}')

def test_runtime_enforces_role_permission():
    class Router:
        async def generate(self, request):
            return ModelResponse('{"kind":"proposal","summary":"x","rationale":"r","tool":"lean_verify","arguments":{},"confidence":0.5}',"m","p")
    class Tool:
        name="lean_verify"; permission="lean.verify"
        async def execute(self,*args): raise AssertionError("must not execute")
    runtime=ResearchAgentRuntime(Router(),ToolRegistry({"lean_verify":Tool()}))
    task=ResearchTask("t","r",ResearchAgentRole.EXPLORER,"x")
    with pytest.raises(PermissionError): asyncio.run(runtime.execute(task))
