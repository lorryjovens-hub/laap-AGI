"""Opt-in, local-only continuity read contract. No new memory store or executor."""
from __future__ import annotations

import hmac
import ipaddress
import json
import os
import re
import urllib.error
import urllib.request

SCHEMA = "laap.continuity.recall/1"
PATH = "/v1/continuity/recall"
MAX_RESPONSE = 262144
_ID = re.compile(r"[A-Za-z0-9_-]{1,96}\Z")


class ContinuityUnavailable(RuntimeError):
    """No authoritative result; never substitute a local memory silently."""


def config():
    brain = os.environ.get("LAAP_CONTINUITY_BRAIN_ID", "")
    token = os.environ.get("LAAP_CONTINUITY_TOKEN", "")
    if not _ID.fullmatch(brain) or len(token) < 32 or not token.isascii() or not token.isprintable() or " " in token:
        raise ContinuityUnavailable("continuity not configured")
    return brain, token


def validate_query(query, limit):
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
        raise ValueError("invalid query")
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("invalid limit")


def loopback(address):
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def install_recall(app, legacy_recall):
    """Reuse the already-running brain's recall handler, not a new singleton.

    Single-owner local deployment only. This route does not secure legacy
    endpoints; do not expose the existing Brain API directly to a network.
    """
    from aiohttp import web

    async def recall(request):
        if not request.remote or not loopback(request.remote):
            raise web.HTTPForbidden()
        try:
            brain, token = config()
        except ContinuityUnavailable:
            raise web.HTTPServiceUnavailable()
        if not hmac.compare_digest(request.headers.get("Authorization", "").encode("utf-8"),
                                   ("Bearer " + token).encode("ascii")):
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
            if not isinstance(body, dict) or set(body) != {"brain_id", "query", "limit"}:
                raise ValueError
            validate_query(body["query"], body["limit"])
        except (ValueError, TypeError):
            raise web.HTTPBadRequest()
        if body["brain_id"] != brain:
            raise web.HTTPForbidden()
        try:
            response = await legacy_recall(request)
            if response.status != 200:
                raise ValueError
            result = json.loads(response.text)
            rows = result["memories"]
            if result.get("error") or not isinstance(rows, list):
                raise ValueError
            memories = []
            for row in rows[:body["limit"]]:
                if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                    raise ValueError
                memories.append({"id": str(row.get("id") or "")[:128], "text": row["text"][:2000]})
        except Exception:
            raise web.HTTPServiceUnavailable() from None
        return web.json_response({"schema": SCHEMA, "brain_id": brain,
                                  "source": "brain-legacy-recall",
                                  "status": "recalled" if memories else "unconfirmed_empty",
                                  "memories": memories},
                                 headers={"Cache-Control": "no-store"})

    app.router.add_post(PATH, recall)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def recall_shared(query: str, limit: int = 5, *, timeout: float = 5.0) -> dict:
    """Read from one explicitly configured local authority; no proxy or fallback."""
    validate_query(query, limit)
    brain, token = config()
    port = os.environ.get("LAAP_CONTINUITY_PORT", "11530")
    if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ContinuityUnavailable("invalid continuity port")
    req = urllib.request.Request(
        "http://127.0.0.1:" + str(int(port)) + PATH,
        data=json.dumps({"brain_id": brain, "query": query, "limit": limit}).encode("utf-8"),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(req, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError
        result = json.loads(raw)
        if result["schema"] != SCHEMA or result["brain_id"] != brain or result["source"] != "brain-legacy-recall":
            raise ValueError
        rows = result["memories"]
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError
        if result["status"] != ("recalled" if rows else "unconfirmed_empty"):
            raise ValueError
        if any(not isinstance(x, dict) or not isinstance(x.get("text"), str)
               or not isinstance(x.get("id"), str) or len(x["text"]) > 2000 for x in rows):
            raise ValueError
        return result
    except (OSError, ValueError, KeyError, TypeError):
        raise ContinuityUnavailable("authoritative recall unavailable") from None
