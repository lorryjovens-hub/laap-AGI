from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Protocol

@dataclass(frozen=True)
class ToolContext:
    run_id: str
    permissions: frozenset[str] = frozenset()
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class ToolResult:
    tool: str
    ok: bool
    output: Any = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

class ResearchTool(Protocol):
    name: str
    permission: str
    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult: ...
