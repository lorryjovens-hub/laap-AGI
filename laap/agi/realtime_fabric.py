"""V7 experimental realtime action runtime; no OS or physical actuator access.
Single process / asyncio loop. Trusted host owns grants and adapters.
"""
from __future__ import annotations

import asyncio
import json
import math
import sqlite3
import time
import uuid
from dataclasses import dataclass
from typing import Any, Awaitable, Callable


@dataclass(frozen=True)
class Frame:
    body: str
    sequence: int
    observed_at: float
    state_ref: str
    epoch: int


@dataclass(frozen=True)
class Action:
    id: str
    body: str
    capability: str
    frame_sequence: int
    epoch: int
    params_json: str
    deadline: float

    @classmethod
    def from_frame(cls, frame: Frame, capability: str, params: dict,
                   ttl: float = 1.0) -> Action:
        if not math.isfinite(ttl) or not 0 < ttl <= 10:
            raise ValueError("invalid action TTL")
        return cls(uuid.uuid4().hex, frame.body, capability, frame.sequence,
                   frame.epoch, json.dumps(params, allow_nan=False,
                   sort_keys=True, separators=(",", ":")), time.monotonic() + ttl)


@dataclass(frozen=True)
class Receipt:
    action_id: str
    status: str
    detail: str


Execute = Callable[[dict], Awaitable[None]]
Verify = Callable[[dict], Awaitable[bool]]
Validate = Callable[[dict], bool]


@dataclass(frozen=True)
class Capability:
    validate: Validate
    execute: Execute
    verify: Verify


class Journal:
    """Durable reservation before dispatch. Pending after crash is UNKNOWN.
    Never retry a reserved action automatically. One active runtime per DB.
    """
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS action_journal (
            id TEXT PRIMARY KEY, body TEXT NOT NULL, capability TEXT NOT NULL,
            status TEXT NOT NULL, detail TEXT NOT NULL, created REAL NOT NULL
        )""")
        self.db.execute("UPDATE action_journal SET status='unknown', "
                        "detail='recovery: reconciliation required' WHERE status='pending'")
        self.db.commit()

    def lookup(self, action_id: str) -> Receipt | None:
        row = self.db.execute("SELECT status, detail FROM action_journal WHERE id=?",
                              (action_id,)).fetchone()
        return Receipt(action_id, *row) if row else None

    def reserve(self, action: Action) -> bool:
        with self.db:
            result = self.db.execute(
                "INSERT OR IGNORE INTO action_journal VALUES (?,?,?,?,?,?)",
                (action.id, action.body, action.capability, "pending", "", time.time()))
        return result.rowcount == 1

    def finish(self, action_id: str, status: str, detail: str) -> Receipt:
        with self.db:
            self.db.execute("UPDATE action_journal SET status=?, detail=? WHERE id=?",
                            (status, detail, action_id))
        return Receipt(action_id, status, detail)

    def close(self):
        self.db.close()


class Runtime:
    """Latest-state perception, per-body serialization and fail-closed dispatch.

    All methods must run on the same event loop. State refs are opaque and
    should be redacted. Adapter execution must support cooperative cancellation.
    Physical devices need independent local fencing and emergency stop.
    """
    def __init__(self, journal: Journal, max_age: float = 0.5,
                 event_sink: Callable[[str, dict], None] | None = None):
        if not math.isfinite(max_age) or max_age <= 0:
            raise ValueError("invalid observation age")
        self.journal = journal
        self.max_age = max_age
        self.event_sink = event_sink
        self.epochs: dict[str, int] = {}
        self.frames: dict[str, Frame] = {}
        self.locks: dict[str, asyncio.Lock] = {}
        self.grants: dict[tuple[str, str], tuple[int, float]] = {}
        self.adapters: dict[tuple[str, str], Capability] = {}
        self.active: dict[str, asyncio.Task] = {}
        self.paused: set[str] = set()

    def register_body(self, body: str):
        if not body or body in self.epochs:
            raise ValueError("invalid or duplicate body")
        self.epochs[body] = 0
        self.locks[body] = asyncio.Lock()

    def register(self, body: str, name: str, cap: Capability):
        if body not in self.epochs or not name or (body, name) in self.adapters:
            raise ValueError("unknown body or duplicate capability")
        self.adapters[body, name] = cap

    def grant(self, body: str, name: str, ttl: float):
        """Trusted host only; not exposed as an agent tool."""
        if (body, name) not in self.adapters or body in self.paused:
            raise ValueError("unavailable capability")
        if not math.isfinite(ttl) or not 0 < ttl <= 300:
            raise ValueError("invalid grant TTL")
        self.grants[body, name] = self.epochs[body], time.monotonic() + ttl

    def observe(self, body: str, sequence: int, state_ref: str) -> Frame:
        if body not in self.epochs or type(sequence) is not int or sequence < 0:
            raise ValueError("invalid observation")
        old = self.frames.get(body)
        if old and sequence <= old.sequence:
            raise ValueError("out-of-order observation")
        frame = Frame(body, sequence, time.monotonic(), state_ref, self.epochs[body])
        self.frames[body] = frame
        self.emit("perception", {"body": body, "sequence": sequence, "epoch": frame.epoch})
        return frame

    def emit(self, event: str, payload: dict):
        # Observability cannot authorize an action or change its outcome.
        if self.event_sink:
            try:
                self.event_sink(event, payload)
            except Exception:
                pass

    def takeover(self, body: str):
        """Fence future dispatch and request cancellation of in-flight work."""
        self.epochs[body] += 1
        self.paused.add(body)
        self.frames.pop(body, None)
        for key in tuple(self.grants):
            if key[0] == body:
                self.grants.pop(key)
        task = self.active.get(body)
        if task and not task.done():
            task.cancel()
        self.emit("takeover", {"body": body, "epoch": self.epochs[body]})

    def resume(self, body: str):
        """Host must reconcile unknown effects before explicitly resuming."""
        if body not in self.epochs or body in self.active:
            raise ValueError("body unavailable")
        self.paused.discard(body)

    def check(self, action: Action) -> str | None:
        now = time.monotonic()
        if action.body in self.paused:
            return "body paused"
        frame = self.frames.get(action.body)
        if not frame or frame.sequence != action.frame_sequence or frame.epoch != action.epoch:
            return "stale or missing frame"
        if self.epochs.get(action.body) != action.epoch:
            return "fenced epoch"
        if now - frame.observed_at > self.max_age:
            return "observation expired"
        if not math.isfinite(action.deadline) or action.deadline <= now:
            return "action deadline"
        grant = self.grants.get((action.body, action.capability))
        if not grant or grant[0] != action.epoch or grant[1] <= now:
            return "no live grant"
        return None

    async def dispatch(self, action: Action) -> Receipt:
        if not isinstance(action.id, str) or not 0 < len(action.id) <= 128:
            raise ValueError("invalid action id")
        lock = self.locks.get(action.body)
        if lock is None:
            return Receipt(action.id, "denied", "unknown body")
        async with lock:
            if self.journal.lookup(action.id):
                return Receipt(action.id, "duplicate", "inspect existing receipt; no dispatch")
            if reason := self.check(action):
                return Receipt(action.id, "denied", reason)
            cap = self.adapters.get((action.body, action.capability))
            try:
                if len(action.params_json) > 16384:
                    raise ValueError
                params = json.loads(action.params_json)
                if type(params) is not dict or cap is None or not cap.validate(params):
                    raise ValueError
            except Exception:
                return Receipt(action.id, "denied", "invalid capability arguments")
            # Re-check at commit boundary. Never ask the model for authorization.
            if reason := self.check(action):
                return Receipt(action.id, "denied", reason)
            if not self.journal.reserve(action):
                return Receipt(action.id, "duplicate", "no dispatch")
            assert cap is not None

            async def run() -> bool:
                if reason := self.check(action):
                    raise RuntimeError(reason)
                await cap.execute(params)
                return await cap.verify(params)

            task = asyncio.create_task(run())
            self.active[action.body] = task
            try:
                grant_expiry = self.grants[action.body, action.capability][1]
                remaining = max(0.0, min(action.deadline, grant_expiry) - time.monotonic())
                verified = await asyncio.wait_for(task, remaining)
                if (self.epochs[action.body] != action.epoch or not verified\n                        or time.monotonic() > min(action.deadline, grant_expiry)):
                    receipt = self.journal.finish(action.id, "unknown", "verification failed or fenced")
                else:
                    receipt = self.journal.finish(action.id, "verified", "postcondition observed")
            except asyncio.CancelledError:
                self.journal.finish(action.id, "unknown", "cancelled; reconcile effects")
                if action.body not in self.paused:
                    self.takeover(action.body)
                raise
            except Exception:
                receipt = self.journal.finish(action.id, "unknown", "timeout or adapter error")
            finally:
                self.active.pop(action.body, None)
            if receipt.status == "unknown":
                self.takeover(action.body)
            self.emit("receipt", {"body": action.body, "id": action.id,
                                  "status": receipt.status})
            return receipt


def cognitive_bus_sink(bus):
    """Optional bridge to existing LAAP CognitiveBus. No raw media or secrets."""
    from laap.agi.cognitive_bus import CognitiveEventType
    def sink(kind: str, payload: dict):
        event = {"perception": CognitiveEventType.PERCEPTION_INCOMING,
                 "receipt": CognitiveEventType.ACTION_TAKEN}.get(kind)
        if event is not None:
            bus.publish(event, "realtime_fabric", {"kind": kind, **payload})
    return sink


class SimulatedBody:
    """In-memory example; intentionally not a desktop/robot driver."""
    def __init__(self):
        self.value = 0
        self.calls = 0

    def capability(self) -> Capability:
        def validate(p):
            return set(p) == {"value"} and type(p["value"]) is int and 0 <= p["value"] <= 100
        async def execute(p):
            self.calls += 1
            self.value = p["value"]
        async def verify(p):
            return self.value == p["value"]
        return Capability(validate, execute, verify)


async def demo():
    journal = Journal(":memory:")
    try:
        runtime = Runtime(journal)
        body = SimulatedBody()
        runtime.register_body("demo")
        runtime.register("demo", "set_value", body.capability())
        runtime.grant("demo", "set_value", 30)
        frame = runtime.observe("demo", 1, "sim:0")
        print(await runtime.dispatch(Action.from_frame(frame, "set_value", {"value": 42})))
    finally:
        journal.close()


if __name__ == "__main__":
    asyncio.run(demo())
