"""V0.1: append-only sessions, optimistic concurrency and fail-closed recovery."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, Callable
from uuid import uuid4

JSON = dict[str, Any]


class Conflict(RuntimeError):
    """Another controller advanced the session."""


class UncertainAction(RuntimeError):
    """An action may already have executed; never retry automatically."""


@dataclass(frozen=True)
class Action:
    capability: str
    arguments: JSON


@dataclass(frozen=True)
class Finish:
    candidate: JSON


@dataclass
class State:
    session_id: str
    sequence: int = 0
    goal: str = ""
    status: str = "new"
    pending: JSON | None = None
    observations: list[JSON] = field(default_factory=list)
    candidate: JSON | None = None
    evidence: JSON | None = None


class Model(Protocol):
    def decide(self, state: State) -> Action | Finish: ...


class Executor(Protocol):
    def execute(self, capability: str, arguments: JSON, action_id: str) -> JSON: ...


class Verifier(Protocol):
    def verify(self, state: State) -> tuple[bool, JSON]: ...


def _encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def _reduce(state: State, kind: str, data: JSON) -> None:
    transitions = {
        ("new", "created"): "ready",
        ("ready", "intent"): "pending",
        ("pending", "observed"): "ready",
        ("ready", "candidate"): "verifying",
        ("verifying", "accepted"): "succeeded",
        ("verifying", "rejected"): "rejected",
    }
    target = transitions.get((state.status, kind))
    if target is None:
        raise ValueError(f"invalid transition: {state.status}/{kind}")
    if kind == "created":
        state.goal = data["goal"]
    elif kind == "intent":
        state.pending = data
    elif kind == "observed":
        if state.pending is None or data["action_id"] != state.pending["action_id"]:
            raise ValueError("observation does not match pending action")
        state.observations.append(data)
        state.pending = None
    elif kind == "candidate":
        state.candidate = data
    else:
        state.evidence = data
    state.status = target
    state.sequence += 1


class Journal:
    """File-backed SQLite event store. No network or model calls in transactions."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path == ":memory:" or not self.path:
            raise ValueError("a durable database path is required")
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS harness_events (
                session_id TEXT NOT NULL, sequence INTEGER NOT NULL,
                kind TEXT NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY (session_id, sequence)
            )""")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA synchronous=FULL")
        return db

    @staticmethod
    def _load(db: sqlite3.Connection, session_id: str) -> State:
        state = State(session_id)
        rows = db.execute(
            "SELECT sequence,kind,payload FROM harness_events "
            "WHERE session_id=? ORDER BY sequence", (session_id,)
        )
        for sequence, kind, payload in rows:
            if sequence != state.sequence + 1:
                raise ValueError("event sequence gap")
            _reduce(state, kind, json.loads(payload))
        return state

    def load(self, session_id: str) -> State:
        with closing(self._connect()) as db:
            state = self._load(db, session_id)
        if state.sequence == 0:
            raise KeyError(session_id)
        return state

    def create(self, goal: str) -> State:
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("goal must be non-empty")
        return self.append(uuid4().hex, 0, "created", {"goal": goal})

    def append(self, session_id: str, expected: int, kind: str, data: JSON) -> State:
        payload = _encode(data)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state = self._load(db, session_id)
            if state.sequence != expected:
                raise Conflict("stale session sequence")
            _reduce(state, kind, json.loads(payload))
            db.execute(
                "INSERT INTO harness_events VALUES (?,?,?,?)",
                (session_id, state.sequence, kind, payload),
            )
        return state


class Harness:
    """One bounded transition per step; executor and verifier are injected.

    Policy must be supplied by the trusted host, not by the model.
    This is not an OS sandbox or a multi-tenant authorization service.
    """

    def __init__(self, journal: Journal, model: Model, executor: Executor,
                 verifier: Verifier, authorize: Callable[[State, Action], bool]):
        self.journal = journal
        self.model = model
        self.executor = executor
        self.verifier = verifier
        self.authorize = authorize

    def step(self, session_id: str) -> State:
        state = self.journal.load(session_id)
        if state.status == "pending":
            raise UncertainAction("reconcile the recorded action before continuing")
        if state.status in {"succeeded", "rejected"}:
            return state
        if state.status == "verifying":
            accepted, evidence = self.verifier.verify(state)
            if type(accepted) is not bool or not isinstance(evidence, dict) or not evidence:
                raise ValueError("verifier must return a bool and non-empty evidence")
            return self.journal.append(session_id, state.sequence,
                                       "accepted" if accepted else "rejected", evidence)
        decision = self.model.decide(state)
        # Reload before trusting the sequence or goal after a model callback.
        current = self.journal.load(session_id)
        if current.sequence != state.sequence:
            raise Conflict("session advanced during planning")
        if isinstance(decision, Finish):
            if not isinstance(decision.candidate, dict):
                raise TypeError("candidate must be a JSON object")
            return self.journal.append(session_id, current.sequence,
                                       "candidate", decision.candidate)
        if not isinstance(decision, Action) or not isinstance(decision.arguments, dict):
            raise TypeError("model must return Action or Finish")
        if not isinstance(decision.capability, str) or not decision.capability.strip():
            raise ValueError("capability must be non-empty")
        # Normalize arguments before authorization; never execute model-supplied code here.
        args = json.loads(_encode(decision.arguments))
        action = Action(decision.capability, args)
        if self.authorize(current, Action(action.capability, json.loads(_encode(args)))) is not True:
            raise PermissionError("capability denied")
        action_id = uuid4().hex
        intent = {"action_id": action_id, "capability": action.capability, "arguments": args}
        pending = self.journal.append(session_id, current.sequence, "intent", intent)
        # The intent commits BEFORE the side effect. An exception leaves it pending.
        result = self.executor.execute(action.capability, args, action_id)
        if not isinstance(result, dict):
            raise TypeError("executor result must be a JSON object")
        return self.journal.append(session_id, pending.sequence, "observed",
                                   {"action_id": action_id, "result": result})

    def reconcile(self, session_id: str, action_id: str, result: JSON) -> State:
        """Trusted operator only; supply independently confirmed outcome.

        Caller must first establish the original executor is no longer in flight.
        Never use this method to silently replay a possibly executed action.
        """
        state = self.journal.load(session_id)
        if state.status != "pending" or state.pending is None:
            raise ValueError("no pending action")
        if state.pending["action_id"] != action_id or not isinstance(result, dict):
            raise ValueError("invalid reconciliation")
        return self.journal.append(session_id, state.sequence, "observed",
                                   {"action_id": action_id, "result": result,
                                    "reconciled": True})
