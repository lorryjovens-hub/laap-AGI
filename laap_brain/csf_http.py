"""Read-only CSF HTTP boundary. Pairing/credential verification belongs to host."""
import json
from aiohttp import web
from laap_brain.csf_stream import StreamError, VerifiedBody

PATH = "/v1/csf/read"


def create_read_app(journal, verify):
    """verify(request) must return server-verified VerifiedBody or None.

    Mount behind authenticated TLS gateway only after review. No write route.
    This intentionally is not mounted on the legacy unauthenticated Brain API.
    """
    app = web.Application(client_max_size=8192)

    async def read(request):
        claim = verify(request)
        if not isinstance(claim, VerifiedBody):
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
            if not isinstance(body, dict) or set(body) != {"epoch", "after_seq", "limit"}:
                raise ValueError
            page = journal.read(claim, **body)
        except (ValueError, TypeError):
            raise web.HTTPBadRequest(text="stream unavailable") from None
        return web.json_response(page, headers={"Cache-Control": "private, no-store"})

    app.router.add_post(PATH, read)
    return app
