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
    state_ref: str = ""

    @classmethod
    def from_frame(cls, frame: Frame, capability: str, params: dict,
                   ttl: float = 1.0) -> Action:
        if not math.isfinite(ttl) or not 0 < ttl <= 10:
            raise ValueError("invalid action TTL")
        return cls(uuid.uuid4().hex, frame.body, capability, frame.sequence,
                   frame.epoch, json.dumps(params, allow_nan=False,
                   sort_keys=True, separators=(",", ":")), time.monotonic() + ttl,
                   frame.state_ref)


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
    # Optional trusted local resource-version probe. Real adapters also need CAS.
    current_version: Callable[[], str] | None = None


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
        self.db.execute("""CREATE TABLE IF NOT EXISTS body_control (
            body TEXT PRIMARY KEY, epoch INTEGER NOT NULL, paused INTEGER NOT NULL
        )""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reconciliation (
            action_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL,
            resolution TEXT NOT NULL, resolved_at REAL NOT NULL
        )""")
        self.db.execute("UPDATE action_journal SET status='unknown', "
                        "detail='recovery: reconciliation required' WHERE status='pending'")
        self.db.commit()

    def unresolved(self, body: str, exclude_id: str = "") -> bool:
        row = self.db.execute(
            "SELECT 1 FROM action_journal WHERE body=? AND status IN "
            "('pending','unknown') AND id<>? LIMIT 1", (body, exclude_id)
        ).fetchone()
        return row is not None

    def control(self, body: str) -> tuple[int, bool] | None:
        row = self.db.execute("SELECT epoch, paused FROM body_control WHERE body=?",
                              (body,)).fetchone()
        return (row[0], bool(row[1])) if row else None

    def open_body(self, body: str) -> tuple[int, bool]:
        # Registration is a new incarnation. Never reuse pre-restart authority.
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO body_control VALUES (?,-1,0)", (body,))
            self.db.execute("UPDATE body_control SET epoch=epoch+1, paused="
                            "CASE WHEN paused=1 OR ? THEN 1 ELSE 0 END WHERE body=?",
                            (self.unresolved(body), body))
            state = self.control(body)
        assert state is not None
        return state

    def set_control(self, body: str, previous: int, epoch: int, paused: bool):
        with self.db:
            result = self.db.execute(
                "UPDATE body_control SET epoch=?, paused=? WHERE body=? AND epoch=?",
                (epoch, paused, body, previous))
            if result.rowcount != 1:
                raise RuntimeError("control incarnation changed")

    def reconcile(self, body: str, action_id: str, evidence_ref: str, resolution: str):
        if resolution not in {"effect_observed", "no_effect_observed", "compensated"}:
            raise ValueError("invalid reconciliation resolution")
        if not isinstance(evidence_ref, str) or not 0 < len(evidence_ref.strip()) <= 512:
            raise ValueError("evidence reference required")
        with self.db:
            result = self.db.execute(
                "UPDATE action_journal SET status='reconciled', detail=? "
                "WHERE id=? AND body=? AND status='unknown'",
                (resolution, action_id, body))
            if result.rowcount != 1:
                raise ValueError("no matching unknown action")
            self.db.execute("INSERT INTO reconciliation VALUES (?,?,?,?)",
                            (action_id, evidence_ref, resolution, time.time()))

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
            result = self.db.execute("UPDATE action_journal SET status=?, detail=? "
                                     "WHERE id=? AND status='pending'",
                                     (status, detail, action_id))
            if result.rowcount != 1:
                raise RuntimeError("invalid journal transition")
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
        self.last_sequence: dict[str, int] = {}
        self.locks: dict[str, asyncio.Lock] = {}
        self.grants: dict[tuple[str, str], tuple[int, float]] = {}
        self.adapters: dict[tuple[str, str], Capability] = {}
        self.active: dict[str, asyncio.Task] = {}
        self.paused: set[str] = set()

    def register_body(self, body: str):
        if not body or body in self.epochs:
            raise ValueError("invalid or duplicate body")
        epoch, paused = self.journal.open_body(body)
        self.epochs[body] = epoch
        if paused:
            self.paused.add(body)
        self.locks[body] = asyncio.Lock()

    def register(self, body: str, name: str, cap: Capability):
        if body not in self.epochs or not name or (body, name) in self.adapters:
            raise ValueError("unknown body or duplicate capability")
        self.adapters[body, name] = cap

    def grant(self, body: str, name: str, ttl: float):
        """Trusted host only; not exposed as an agent tool."""
        if ((body, name) not in self.adapters or body in self.paused
                or self.journal.unresolved(body)
                or self.journal.control(body) != (self.epochs[body], False)):
            raise ValueError("unavailable capability")
        if not math.isfinite(ttl) or not 0 < ttl <= 300:
            raise ValueError("invalid grant TTL")
        self.grants[body, name] = self.epochs[body], time.monotonic() + ttl

    def observe(self, body: str, sequence: int, state_ref: str) -> Frame:
        if (body not in self.epochs or type(sequence) is not int or sequence < 0
                or not isinstance(state_ref, str) or not 0 < len(state_ref) <= 512):
            raise ValueError("invalid observation")
        if sequence <= self.last_sequence.get(body, -1):
            raise ValueError("out-of-order observation")
        frame = Frame(body, sequence, time.monotonic(), state_ref, self.epochs[body])
        self.frames[body] = frame
        self.last_sequence[body] = sequence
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
        previous = self.epochs[body]
        self.epochs[body] += 1
        self.paused.add(body)
        self.frames.pop(body, None)
        self.last_sequence.pop(body, None)
        for key in tuple(self.grants):
            if key[0] == body:
                self.grants.pop(key)
        task = self.active.get(body)
        if task and not task.done():
            task.cancel()
        self.journal.set_control(body, previous, self.epochs[body], True)
        self.emit("takeover", {"body": body, "epoch": self.epochs[body]})

    def resume(self, body: str):
        """Host must reconcile unknown effects before explicitly resuming."""
        if body not in self.epochs or body in self.active:
            raise ValueError("body unavailable")
        if self.journal.unresolved(body):
            raise ValueError("unresolved effects require reconciliation")
        self.journal.set_control(body, self.epochs[body], self.epochs[body], False)
        self.frames.pop(body, None)
        self.paused.discard(body)

    def reconcile(self, body: str, action_id: str, evidence_ref: str, resolution: str):
        """Trusted host attests inspected evidence; not exposed to model tools."""
        if (body not in self.paused or body in self.active
                or self.journal.control(body) != (self.epochs.get(body), True)):
            raise ValueError("body must be paused and idle")
        self.journal.reconcile(body, action_id, evidence_ref, resolution)
        self.emit("reconciliation", {"body": body, "id": action_id, "resolution": resolution})

    def check(self, action: Action) -> str | None:
        now = time.monotonic()
        if action.body in self.paused:
            return "body paused"
        if self.journal.control(action.body) != (action.epoch, False):
            return "durable control epoch mismatch"
        if self.journal.unresolved(action.body, exclude_id=action.id):
            return "unresolved previous action"
        frame = self.frames.get(action.body)
        if not frame or frame.sequence != action.frame_sequence or frame.epoch != action.epoch:
            return "stale or missing frame"
        if frame.state_ref != action.state_ref:
            return "resource version mismatch"
        if self.epochs.get(action.body) != action.epoch:
            return "fenced epoch"
        if now - frame.observed_at > self.max_age:
            return "observation expired"
        if not math.isfinite(action.deadline) or action.deadline <= now:
            return "action deadline"
        grant = self.grants.get((action.body, action.capability))
        if not grant or grant[0] != action.epoch or grant[1] <= now:
            return "no live grant"
        adapter = self.adapters.get((action.body, action.capability))
        if adapter and adapter.current_version is not None:
            try:
                if adapter.current_version() != frame.state_ref:
                    return "live resource version mismatch"
            except Exception:
                return "resource version unavailable"
        return None

    async def dispatch(self, action: Action, *, reserve=None) -> Receipt:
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
            if not (reserve or self.journal.reserve)(action):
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
                async with asyncio.timeout(remaining):
                    verified = await task
                # A cooperative adapter can swallow cancellation. The caller's
                # cancellation still forbids a verified result or further work.
                if asyncio.current_task().cancelling():
                    raise asyncio.CancelledError
                if (self.epochs[action.body] != action.epoch or not verified
                        or time.monotonic() > min(action.deadline, grant_expiry)):
                    receipt = self.journal.finish(action.id, "unknown", "verification failed or fenced")
                else:
                    receipt = self.journal.finish(action.id, "verified", "postcondition observed")
            except asyncio.CancelledError:
                self.journal.finish(action.id, "unknown", "cancelled; reconcile effects")
                if action.body not in self.paused:
                    self.takeover(action.body)
                raise
            except Exception:
                if asyncio.current_task().cancelling():
                    self.journal.finish(action.id, "unknown", "cancelled; reconcile effects")
                    if action.body not in self.paused:
                        self.takeover(action.body)
                    raise asyncio.CancelledError from None
                receipt = self.journal.finish(action.id, "unknown", "timeout or adapter error")
            finally:
                self.active.pop(action.body, None)
                # A committed attempt consumes its observation; require fresh feedback.
                if self.frames.get(action.body) is not None:
                    self.frames.pop(action.body, None)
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
