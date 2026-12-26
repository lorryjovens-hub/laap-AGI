"""Real local WebSocket transport; no remote service or credentials."""
import asyncio
import os
import unittest

from laap.agi.realtime_duplex import Config, DuplexState, DuplexSession, WebSocketTransport
from test_realtime_duplex import updated, event, created, delta, done


@unittest.skipUnless(os.environ.get("LAAP_WS_TEST") == "1", "requires aiohttp loopback")
class LoopbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_socket_barge_in(self):
        import aiohttp
        from aiohttp import web
        config = Config("configured-model", "marin")
        seen = []
        server_done = asyncio.Event()
        async def handler(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            try:
                update = await ws.receive_json()
                seen.append(update)
                await ws.send_json(updated(config))
                seen.append(await ws.receive_json())
                for name in ("input_audio_buffer.speech_started", "input_audio_buffer.speech_stopped"):
                    await ws.send_json(event(name))
                await ws.send_json(event("input_audio_buffer.committed",item_id="user_1"))
                create = await ws.receive_json()
                seen.append(create)
                await ws.send_json(created(create))
                await ws.send_json(delta(b"x"*1920))
                seen.append(await ws.receive_json())
                cancel = await ws.receive_json()
                seen.append(cancel)
                truncate = await ws.receive_json()
                seen.append(truncate)
                await ws.send_json(dict(truncate,type="conversation.item.truncated"))
                await ws.send_json(done(status="cancelled"))
                server_done.set()
                async for _ in ws:
                    pass
            finally:
                await ws.close()
            return ws

        app = web.Application()
        app.router.add_get("/voice", handler)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        try:
            async with aiohttp.ClientSession(trust_env=False) as http:
                async with http.ws_connect(f"http://127.0.0.1:{port}/voice") as ws:
                    state = DuplexState(config,stop=lambda lease:0)
                    session = DuplexSession(state,WebSocketTransport(ws))
                    try:
                        await session.start()
                        await asyncio.wait_for(session.receive_once(),2)
                        await session.append(b"xx")
                        for _ in range(5):
                            await asyncio.wait_for(session.receive_once(),2)
                        lease = state.pull(960)
                        self.assertIsNotNone(lease)
                        await session.acknowledge(lease.token)
                        await session.append(b"yy")
                        await session.interrupt()
                        for _ in range(2):
                            await asyncio.wait_for(session.receive_once(),2)
                        await asyncio.wait_for(server_done.wait(),2)
                        self.assertEqual(seen[-1]["audio_end_ms"],20)
                        self.assertEqual(seen[-2]["type"],"response.cancel")
                        self.assertEqual(seen[-3]["type"],"input_audio_buffer.append")
                        self.assertIsNone(state.pull())
                    finally:
                        await session.close()
        finally:
            await runner.cleanup()
