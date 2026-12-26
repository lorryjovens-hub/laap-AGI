"""V7.1c scoped desktop embodiment, no global input injection.

The trusted host owns the surface, the mailbox, and the single-use approval
path. Model output is a proposal, not authorization. One asyncio/UI thread.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import time
import uuid
from dataclasses import dataclass
from typing import Protocol, Callable

from laap.agi.realtime_fabric import Action, Capability, Receipt, Runtime
from laap.agi.realtime_gateway import Gateway, Result, parse_json
from laap.agi.realtime_media import (
    CognitiveScheduler, CognitionContext, Mailbox, MediaEvent, Modality,
    Publish, StreamSpec,
)


TEXT_CAP = "scratchpad.set_text"
MARK_CAP = "scratchpad.set_mark"


def valid_text(value):
    if type(value) is not str or len(value) > 512:
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    # Single-line plain text only, not commands, control characters or markup.
    return all(ch.isprintable() for ch in value)


def validate_value(capability, value):
    if capability == TEXT_CAP:
        return valid_text(value)
    if capability == MARK_CAP:
        return type(value) is bool
    return False


@dataclass(frozen=True, slots=True)
class Snapshot:
    version: str
    text: str
    marked: bool

    def semantic_tree(self):
        return [
            {"id": "scratchpad.text", "role": "textbox", "name": "Scratchpad",
             "value": self.text, "capability": TEXT_CAP},
            {"id": "scratchpad.mark", "role": "checkbox", "name": "Marked",
             "value": self.marked, "capability": MARK_CAP},
        ]


class Surface(Protocol):
    def snapshot(self) -> Snapshot: ...
    def compare_and_set(self, version: str, capability: str, value) -> Snapshot: ...


class Scratchpad:
    """Bounded local scratchpad state, shared by headless and Tk UI tests."""

    def __init__(self):
        self._id = uuid.uuid4().hex
        self._revision = 0
        self._text = ""
        self._marked = False

    def snapshot(self):
        return Snapshot(f"{self._id}:{self._revision}", self._text, self._marked)

    def set_user_value(self, capability, value):
        if not validate_value(capability, value):
            raise ValueError("invalid scratchpad value")
        if capability == TEXT_CAP and self._text != value:
            self._text = value
            self._revision += 1
        elif capability == MARK_CAP and self._marked != value:
            self._marked = value
            self._revision += 1
        return self.snapshot()

    def compare_and_set(self, version, capability, value):
        if version != self.snapshot().version:
            raise RuntimeError("scratchpad version changed")
        return self.set_user_value(capability, value)


def surface_capability(surface: Surface, name: str) -> Capability:
    """Local compare-and-set is synchronous at the effect boundary."""
    completed: Snapshot | None = None

    def validate(p):
        return (type(p) is dict and set(p) == {"version", "value"}
                and type(p["version"]) is str and 0 < len(p["version"]) <= 128
                and validate_value(name, p["value"]))

    async def execute(p):
        nonlocal completed
        completed = None
        if not validate(p):
            raise ValueError("invalid scratchpad action")
        completed = surface.compare_and_set(p["version"], name, p["value"])

    async def verify(p):
        now = surface.snapshot()
        actual = now.text if name == TEXT_CAP else now.marked
        return completed is not None and now == completed and actual == p["value"]

    return Capability(validate, execute, verify, lambda: surface.snapshot().version)


@dataclass(frozen=True, slots=True)
class Review:
    token: str
    sequence: int
    generation: int
    version: str
    capability: str
    value: str | bool
    expires_at: float

    def summary(self):
        # Display the validated effect, not model-supplied explanations.
        return f"{self.capability}: {json.dumps(self.value, ensure_ascii=False)}"


@dataclass(frozen=True, slots=True)
class Request:
    sequence: int
    generation: int
    version: str


class DesktopSession:
    """Single scratchpad body, one pending proposal, explicit host approval.

    This object is only for trusted UI code, never an agent tool or network API.
    Human review can exceed inference expiry, but a new action frame is minted
    only when the original resource version and generation still match.
    """

    def __init__(self, surface: Surface, runtime: Runtime, mailbox: Mailbox,
                 scheduler: CognitiveScheduler, *, review_seconds: float = 30):
        if (scheduler.mailbox is not mailbox or type(review_seconds) not in (int, float)
                or not math.isfinite(review_seconds) or not 0 < review_seconds <= 120):
            raise ValueError("invalid desktop session")
        self.surface, self.runtime = surface, runtime
        self.mailbox, self.scheduler = mailbox, scheduler
        self.body = mailbox.body
        self.review_seconds = review_seconds
        self.runtime.register_body(self.body)
        for name in (TEXT_CAP, MARK_CAP):
            self.runtime.register(self.body, name, surface_capability(surface, name))
        self.mailbox.register("desktop-intent", StreamSpec(Modality.INTENT, 1, 30, 16384))
        self.mailbox.register("desktop-vision", StreamSpec(Modality.VISION, 1, 10, 4 * 1024 * 1024))
        self._sequence = 0
        self._frame_sequence = 0
        self.request: Request | None = None
        self.review: Review | None = None
        self.observation: str | None = None
        self._applying = False
        self.closed = False

    def submit(self, intent: str) -> Publish:
        if self.closed or self._applying or self.body in self.runtime.paused:
            raise ValueError("desktop session unavailable")
        if not valid_text(intent) or not intent.strip():
            raise ValueError("invalid intent")
        snapshot = self.surface.snapshot()
        # Host-selected app scope and exact current semantic tree; no arbitrary
        # OS controls. This payload may be sent only along a configured route.
        payload = json.dumps({"intent": intent, "application": "LAAP scratchpad",
            "elements": snapshot.semantic_tree(), "proposal_arguments": {"value": "desired value"}},
            ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.scheduler.interrupt()
        self.review = self.request = None
        self._sequence += 1
        status = self.mailbox.publish("desktop-intent", self._sequence, payload)
        if status == Publish.ACCEPTED:
            self.request = Request(self._sequence, self.scheduler.generation, snapshot.version)
        return status

    def submit_capture(self, png: bytes, *, captured_at: float) -> Publish:
        if self.closed or self._applying or self.body in self.runtime.paused:
            raise ValueError("desktop session unavailable")
        if type(png) is not bytes or not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("expected PNG capture")
        self._sequence += 1
        return self.mailbox.publish("desktop-vision", self._sequence, png,
                                    captured_at=captured_at)

    def accept(self, event: MediaEvent, context: CognitionContext, result: Result):
        """Trusted scheduler sink. Vision proposals are never action candidates."""
        if (self.closed or self._applying or self.body in self.runtime.paused
                or context.generation != self.scheduler.generation
                or self.mailbox.clock() >= min(context.deadline, event.expires_at)
                or (event.body, event.source, event.sequence, context.generation)
                != (result.body, result.source, result.sequence, result.generation)
                or event.body != self.body):
            return
        proposal = result.proposal
        if event.source == "desktop-vision" and event.modality == Modality.VISION:
            if proposal.kind == "observation":
                self.observation = proposal.text
            return
        request = self.request
        if (event.source != "desktop-intent" or event.modality != Modality.INTENT
                or request is None or (request.sequence, request.generation)
                != (event.sequence, context.generation)):
            return
        # A request can produce at most one review, even if a sink is replayed.
        self.request = None
        if self.surface.snapshot().version != request.version:
            return
        if proposal.kind == "observation":
            self.observation = proposal.text
            return
        if proposal.kind != "proposal":
            return
        try:
            args = parse_json(proposal.arguments_json)
            if type(args) is not dict or set(args) != {"value"}:
                return
            if not validate_value(proposal.capability, args["value"]):
                return
        except (TypeError, ValueError, RecursionError):
            return
        self.review = Review(uuid.uuid4().hex, event.sequence, context.generation,
                             request.version, proposal.capability, args["value"],
                             self.mailbox.clock() + self.review_seconds)

    def reject(self):
        self.review = self.request = None
        self.scheduler.interrupt()

    async def approve(self, token: str) -> Receipt:
        """A local UI callback, bound to the displayed single-use review token."""
        review = self.review
        if review is None or review.token != token or self._applying:
            return Receipt("", "denied", "no matching review")
        self.review = None  # consume before first await
        if (self.closed or review.expires_at <= self.mailbox.clock()
                or review.generation != self.scheduler.generation
                or self.surface.snapshot().version != review.version
                or self.body in self.runtime.paused):
            return Receipt("", "denied", "review stale or paused")
        self._applying = True
        action = None
        try:
            # Use a fresh runtime observation of the SAME reviewed version.
            self._frame_sequence = max(self._frame_sequence,
                self.runtime.last_sequence.get(self.body, -1)) + 1
            frame = self.runtime.observe(self.body, self._frame_sequence, review.version)
            action = Action.from_frame(frame, review.capability,
                {"version": review.version, "value": review.value}, ttl=1)
            self.runtime.grant(self.body, review.capability, 1)
            return await self.runtime.dispatch(action)
        finally:
            self.runtime.grants.pop((self.body, review.capability), None)
            self._applying = False

    def takeover(self):
        self.review = self.request = None
        self.scheduler.interrupt()
        self.runtime.takeover(self.body)

    def resume(self):
        if self.closed or self._applying:
            raise ValueError("desktop session unavailable")
        self.runtime.resume(self.body)

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.takeover()
        finally:
            self.scheduler.close()


@dataclass(frozen=True, slots=True)
class Capture:
    png: bytes
    captured_at: float
    digest: str


def capture_region(box: tuple[int, int, int, int], *, grab=None,
                   clock: Callable[[], float] = time.monotonic) -> Capture:
    """Explicit host-selected visible screen region. Never capture entire screen.

    Pillow is optional. Screen pixels can include overlapping windows; host
    must obtain consent and check region visibility before calling this helper.
    This is not a security-grade OS window isolation mechanism.
    """
    if (type(box) is not tuple or len(box) != 4
            or any(type(x) is not int or abs(x) > 100000 for x in box)):
        raise ValueError("invalid capture region")
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    if not 0 < w <= 1920 or not 0 < h <= 1080:
        raise ValueError("capture region exceeds limit")
    if grab is None:
        from PIL import ImageGrab
        grab = ImageGrab.grab
    stamp = clock()
    image = grab(bbox=box)
    # HiDPI/virtual desktop semantics vary; do not silently resize or upload.
    if image.size != (w, h):
        raise ValueError("capture geometry mismatch")
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    png = buf.getvalue()
    if len(png) > 4 * 1024 * 1024:
        raise ValueError("capture byte budget exceeded")
    return Capture(png, stamp, hashlib.sha256(png).hexdigest())


class CaptureSampler:
    """Bounded latest-frame sampler. Caller selects capture region and cadence."""
    def __init__(self, min_interval: float = .25):
        if (type(min_interval) not in (float, int) or not math.isfinite(min_interval)
                or not 0 < min_interval <= 10):
            raise ValueError("invalid interval")
        self.min_interval = min_interval
        self.last_at = -math.inf
        self.last_digest = None

    def sample(self, box, *, grab=None, clock=time.monotonic) -> Capture | None:
        if clock() - self.last_at < self.min_interval:
            return None
        capture = capture_region(box, grab=grab, clock=clock)
        self.last_at = capture.captured_at
        if capture.digest == self.last_digest:
            return None
        self.last_digest = capture.digest
        return capture

    def reset(self):
        self.last_at = -math.inf
        self.last_digest = None


class DemoProvider:
    """Offline deterministic proposal generator; not an LLM."""
    async def stream(self, event: MediaEvent, max_output_tokens: int):
        if event.modality == Modality.VISION:
            obj = {"kind": "observation", "text": "Local PNG received (not interpreted).",
                   "capability": None, "arguments": {}}
        else:
            intent = parse_json(event.payload)["intent"]
            if intent.startswith("text:") and valid_text(intent[5:]):
                cap, value = TEXT_CAP, intent[5:]
            elif intent in ("mark:on", "mark:off"):
                cap, value = MARK_CAP, intent == "mark:on"
            else:
                cap, value = None, None
            obj = ({"kind": "proposal", "text": "", "capability": cap, "arguments": {"value": value}}
                if cap else {"kind": "observation", "text": "Use text:hello or mark:on/off.",
                             "capability": None, "arguments": {}})
        yield json.dumps(obj, ensure_ascii=False)


def demo_gateway(body: str):
    gateway = Gateway()
    gateway.register("offline", DemoProvider())
    gateway.route(body, "desktop-intent", Modality.INTENT, ("offline",))
    gateway.route(body, "desktop-vision", Modality.VISION, ("offline",))
    return gateway
