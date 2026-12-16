"""Read-only MCP discovery adapter. No remote action execution or auto-registration."""
from __future__ import annotations

import asyncio
import hashlib
import math
from dataclasses import dataclass
from laap.agi.realtime_sac import canonical, ident, CompileError


@dataclass(frozen=True, slots=True)
class ToolDescriptor:
    name: str
    schema_json: str
    schema_digest: str


async def discover_tools(session, allowed_names: tuple[str,...], *, timeout: float=5):
    """Use an already authenticated MCP SDK ClientSession (host-owned).

    Only list_tools is called; descriptions/annotations are not trusted.
    Explicit allowlist, bounded pagination and exact schema fingerprints.
    Discovery does not register a SAC capability or approve effects.
    """
    if (type(allowed_names) is not tuple or not 0<len(allowed_names)<=128
            or len(set(allowed_names))!=len(allowed_names)
            or type(timeout) not in (int,float) or not math.isfinite(timeout)
            or not 0<timeout<=30):
        raise CompileError("invalid discovery configuration")
    for name in allowed_names:
        ident(name)
    allowed=set(allowed_names)
    found={}
    seen=set()
    cursors=set()
    cursor=None
    async with asyncio.timeout(timeout):
        for _ in range(16):
            result=await session.list_tools(cursor=cursor)
            tools=result.tools
            if len(tools)>128:
                raise CompileError("MCP page too large")
            for tool in tools:
                name=ident(tool.name)
                if name in seen or len(seen)>=512:
                    raise CompileError("duplicate or excessive MCP tools")
                seen.add(name)
                if name not in allowed:
                    continue
                schema=tool.inputSchema
                if type(schema) is not dict or schema.get("type")!="object":
                    raise CompileError("invalid MCP schema")
                raw=canonical(schema)
                if len(raw.encode("utf-8"))>16384:
                    raise CompileError("MCP schema too large")
                found[name]=ToolDescriptor(name,raw,hashlib.sha256(raw.encode("utf-8")).hexdigest())
            cursor=result.nextCursor
            if cursor is None:
                if set(found)!=allowed:
                    raise CompileError("configured tool missing")
                return tuple(found[n] for n in sorted(found))
            if type(cursor) is not str or not 0<len(cursor)<=1024 or cursor in cursors:
                raise CompileError("invalid MCP cursor")
            cursors.add(cursor)
    raise CompileError("MCP pagination limit exceeded")
