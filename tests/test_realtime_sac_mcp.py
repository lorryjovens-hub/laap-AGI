import asyncio
import unittest
from types import SimpleNamespace as NS
from laap.agi.realtime_sac_mcp import discover_tools
from laap.agi.realtime_sac import CompileError


def tool(name, schema=None):
    return NS(name=name,inputSchema=schema or {"type":"object","properties":{}})


class Session:
    def __init__(self,pages):
        self.pages=pages
        self.calls=[]
    async def list_tools(self,cursor=None):
        self.calls.append(cursor)
        return self.pages[cursor]


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_allowed_metadata_only(self):
        s=Session({None:NS(tools=[tool("a"),tool("shell")],nextCursor="next"),
                   "next":NS(tools=[tool("b")],nextCursor=None)})
        result=await discover_tools(s,("b","a"))
        self.assertEqual([r.name for r in result],["a","b"])
        self.assertEqual(s.calls,[None,"next"])
        self.assertEqual(len(result[0].schema_digest),64)

    async def test_missing_and_duplicate_rejected(self):
        for tools in ([tool("a"),tool("a")],[tool("b")]):
            with self.assertRaises(CompileError):
                await discover_tools(Session({None:NS(tools=tools,nextCursor=None)}),("a",))

    async def test_cursor_loop(self):
        s=Session({None:NS(tools=[],nextCursor="x"),"x":NS(tools=[],nextCursor="x")})
        with self.assertRaises(CompileError):
            await discover_tools(s,("a",))

    async def test_schema_limit(self):
        s=Session({None:NS(tools=[tool("a",{"type":"object","description":"x"*17000})],nextCursor=None)})
        with self.assertRaises(CompileError):
            await discover_tools(s,("a",))

    async def test_timeout(self):
        class Slow:
            async def list_tools(self,cursor=None):
                await asyncio.sleep(10)
        with self.assertRaises(TimeoutError):
            await discover_tools(Slow(),("a",),timeout=.01)
