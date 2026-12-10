"""V2.1 production research-agent runtime contracts and model adapter."""
from __future__ import annotations
from dataclasses import dataclass, field
import json
from typing import Any, Protocol
from ..models_gateway.base import ModelRequest, ModelResponse
from ..models_gateway.router import ModelRouter
from ..research_lab import AgentFinding, ResearchAgentRole, ResearchTask
from ..tools.base import ToolContext, ToolResult
from ..tools.registry import ToolRegistry

ROLE_PERMISSIONS: dict[ResearchAgentRole,frozenset[str]] = {
    ResearchAgentRole.EXPLORER: frozenset({"math.read","graph.read","rag.read"}),
    ResearchAgentRole.LITERATURE: frozenset({"math.read","source.read","rag.read"}),
    ResearchAgentRole.COUNTEREXAMPLE: frozenset({"math.read","calculator.execute"}),
    ResearchAgentRole.PROOF: frozenset({"math.read","graph.read","rag.read"}),
    ResearchAgentRole.FORMALIZER: frozenset({"math.read","rag.read","lean.verify"}),
    ResearchAgentRole.CRITIC: frozenset({"math.read","graph.read","rag.read","lean.verify"}),
    ResearchAgentRole.SYNTHESIZER: frozenset({"math.read","graph.read","rag.read"}),
}

@dataclass(frozen=True)
class AgentProposal:
    kind: str
    summary: str
    rationale: str
    tool: str|None = None
    arguments: dict[str,Any] = field(default_factory=dict)
    confidence: float = 0.0

class AgentOutputParser:
    @staticmethod
    def parse(text: str) -> AgentProposal:
        try:
            data=json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError("agent output must be valid JSON") from exc
        if not isinstance(data,dict):
            raise ValueError("agent output must be an object")
        summary=str(data.get("summary","")).strip()
        rationale=str(data.get("rationale","")).strip()
        kind=str(data.get("kind","proposal")).strip()
        confidence=float(data.get("confidence",0.0))
        if not 0.0 <= confidence <= 1.0: raise ValueError("confidence must be in [0,1]")
        tool=data.get("tool")
        if tool is not None: tool=str(tool).strip()
        arguments=data.get("arguments",{})
        if not isinstance(arguments,dict): raise ValueError("arguments must be an object")
        if not summary: raise ValueError("summary must not be empty")
        return AgentProposal(kind,summary,rationale,tool,arguments,confidence)

class ResearchAgentRuntime:
    """Role-permissioned async model/tool boundary. It never mutates MUG directly."""
    def __init__(self, router: ModelRouter, tools: ToolRegistry, max_tool_calls: int = 2):
        if max_tool_calls < 0: raise ValueError("max_tool_calls must be non-negative")
        self.router=router; self.tools=tools; self.max_tool_calls=max_tool_calls

    def _system(self, role: ResearchAgentRole) -> str:
        return ("You are a mathematical research agent. Return ONLY JSON with keys "
                "kind, summary, rationale, tool, arguments, confidence. Never claim verification "
                "unless the supplied trusted tool explicitly reports kernel verification. "
                f"Your role is {role.value}.")

    async def execute(self, task: ResearchTask, context: str = "") -> AgentFinding:
        permissions=ROLE_PERMISSIONS[task.role]
        prompt=(f"Objective: {task.objective}\nContext: {context}\n"
                "Produce the strongest research proposal available. If a trusted tool is needed, "
                "request at most one allowed tool call in the JSON output.")
        response: ModelResponse=await self.router.generate(ModelRequest(
            task=f"math.{task.role.value}",prompt=prompt,system=self._system(task.role),
            metadata={"run_id":task.run_id,"task_id":task.task_id,"role":task.role.value}))
        proposal=AgentOutputParser.parse(response.text)
        evidence_ids=[]
        metadata={"provider":response.provider,"model":response.model,"proposal":proposal.__dict__}
        if proposal.tool:
            if self.max_tool_calls < 1: raise PermissionError("tool calls disabled")
            tool=self.tools._tools.get(proposal.tool)
            if tool is None: raise ValueError(f"unknown requested tool: {proposal.tool}")
            if tool.permission not in permissions: raise PermissionError(f"role {task.role.value} cannot use {proposal.tool}")
            result:ToolResult=await self.tools.execute(proposal.tool,proposal.arguments,ToolContext(task.run_id,permissions,{"task_id":task.task_id,"role":task.role.value}))
            metadata["tool_result"]={"tool":result.tool,"ok":result.ok,"error":result.error,"metadata":result.metadata}
            if result.ok and result.metadata.get("evidence_id"): evidence_ids.append(str(result.metadata["evidence_id"]))
            if not result.ok: metadata["tool_error"]=result.error
        return AgentFinding(f"{task.task_id}:finding",task.task_id,proposal.kind,proposal.summary,tuple(evidence_ids),proposal.confidence,metadata)
