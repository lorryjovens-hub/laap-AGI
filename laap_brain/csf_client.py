"""Read-only CSF transport and projection validation for desktop consumers."""
from dataclasses import dataclass
import json
import urllib.request
from urllib.parse import urlsplit
from laap_brain.csf_stream import SCHEMA, ident, number, projection, refs, StreamError, _PHASE


@dataclass(frozen=True)
class Cursor:
    brain_id: str
    epoch: str
    seq: int = 0
    memory_revision: int = 0

    def __post_init__(self):
        ident(self.brain_id)
        ident(self.epoch)
        number(self.seq)
        number(self.memory_revision)


def accept_page(cursor, page):
    """Validate the entire page before advancing; no callbacks or dispatch."""
    if not isinstance(page, dict) or (page.get("schema"), page.get("brain_id"), page.get("epoch")) != (SCHEMA, cursor.brain_id, cursor.epoch) or page.get("shouldDispatchAction") is not False:
        raise StreamError("invalid_page")
    frames = page.get("frames")
    head, end = number(page.get("head")), number(page.get("cursor"))
    if not isinstance(frames, list) or len(frames) > 64 or head < end or end != cursor.seq + len(frames):
        raise StreamError("invalid_page")
    if page.get("has_more") is not (end < head) or (not frames and end < head):
        raise StreamError("invalid_page")
    revision = cursor.memory_revision
    for i, frame in enumerate(frames, cursor.seq + 1):
        if not isinstance(frame, dict) or (frame.get("schema"), frame.get("brain_id"), frame.get("epoch")) != (SCHEMA, cursor.brain_id, cursor.epoch):
            raise StreamError("invalid_frame")
        if frame.get("shouldDispatchAction") is not False or number(frame.get("seq")) != i or number(frame.get("parent_seq")) != i-1:
            raise StreamError("invalid_frame")
        ident(frame.get("event_id"))
        ident(frame.get("source_body_id"))
        if frame.get("phase") not in _PHASE:
            raise StreamError("invalid_frame")
        revision = number(frame.get("memory_revision"), revision)
        projection(frame.get("state"))
        refs(frame.get("memory_refs"))
        refs(frame.get("task_refs"))
    return Cursor(cursor.brain_id, cursor.epoch, end, revision)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_page(base_url, token, cursor, limit=32, timeout=5):
    url = urlsplit(base_url)
    local = url.scheme == "http" and url.hostname in {"127.0.0.1", "::1"}
    if (url.scheme != "https" and not local) or not url.hostname or url.username or url.password or url.query or url.fragment or url.path not in ("", "/"):
        raise StreamError("invalid_endpoint")
    if not isinstance(token, str) or len(token) < 32 or not token.isascii() or not token.isprintable() or " " in token:
        raise StreamError("invalid_credential")
    number(limit, 1, 64)
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/csf/read",
        data=json.dumps({"epoch": cursor.epoch, "after_seq": cursor.seq, "limit": limit}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST")
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(req, timeout=timeout) as response:
            raw = response.read(262145)
        if len(raw) > 262144:
            raise ValueError
        page = json.loads(raw)
        next_cursor = accept_page(cursor, page)
        return next_cursor, page
    except (OSError, ValueError, TypeError, KeyError):
        raise StreamError("read_unavailable") from None
