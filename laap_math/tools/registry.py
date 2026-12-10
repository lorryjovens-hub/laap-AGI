from __future__ import annotations
from collections.abc import Mapping
from .base import ResearchTool, ToolContext, ToolResult

class ToolRegistry:
    def __init__(self, tools: Mapping[str, ResearchTool] = {}): self._tools=dict(tools)
    def register(self, tool: ResearchTool) -> None: self._tools[tool.name]=tool
    def names(self) -> tuple[str,...]: return tuple(sorted(self._tools))
    async def execute(self, name: str, arguments: dict, context: ToolContext) -> ToolResult:
        tool=self._tools.get(name)
        if tool is None: return ToolResult(name,False,error="unknown tool")
        if tool.permission not in context.permissions: return ToolResult(name,False,error="permission denied")
        return await tool.execute(arguments,context)
