"""Opt-in local CSF gateway with device credentials and bounded long polling."""
import asyncio
from aiohttp import web
from laap_brain.csf_http import create_read_app
from laap_brain.csf_stream import StreamError, number


def create_gateway(journal, authority):
    if authority.journal is not journal:
        raise StreamError("authority_mismatch")

    def verify(request):
        return authority.verify(request.headers.get("Authorization", ""))

    app = create_read_app(journal, verify)

    async def subscribe(request):
        claim = verify(request)
        if claim is None:
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
            if not isinstance(body, dict) or set(body) != {"epoch", "after_seq", "limit", "wait_ms"}:
                raise ValueError
            wait = number(body.pop("wait_ms"), 0, 10000)
            deadline = asyncio.get_running_loop().time() + wait / 1000
            while True:
                # Recheck revocation during wait. The response is read-only.
                if verify(request) != claim:
                    raise web.HTTPUnauthorized()
                page = await asyncio.to_thread(journal.read, claim, **body)
                if page["frames"] or asyncio.get_running_loop().time() >= deadline:
                    return web.json_response(page, headers={"Cache-Control": "private, no-store"})
                await asyncio.sleep(0.15)
        except (ValueError, TypeError):
            raise web.HTTPBadRequest(text="stream unavailable") from None

    app.router.add_post("/v1/csf/subscribe", subscribe)
    return app
