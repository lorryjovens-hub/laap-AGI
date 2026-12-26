"""V7.2a Semantic Action Compiler: bounded IR, deterministic DAG, reviewed effects.

Trusted host owns registry, runtime, observation and review. Model-generated
JSON is untrusted. No plan can grant authority or invoke arbitrary tools.
Single event loop, exclusive host owner of the bound bodies.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
import time
import uuid
from dataclasses import dataclass
from typing import Callable

from laap.agi.realtime_fabric import Action, Receipt, Runtime
from laap.agi.realtime_gateway import parse_json


MAX_IR_BYTES = 32768
MAX_STEPS = 32


class CompileError(ValueError):
    pass


def ident(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
        raise CompileError("invalid identifier")
    return value


def canonical(value):
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                         allow_nan=False, separators=(",", ":"))
        raw.encode("utf-8")
        return raw
    except (ValueError, TypeError, RecursionError, UnicodeError, OverflowError):
        raise CompileError("invalid JSON value") from None


def arguments(raw):
    try:
        value = parse_json(raw)
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise CompileError("invalid arguments") from None
    if type(value) is not dict or len(canonical(value).encode("utf-8")) > 8192:
        raise CompileError("invalid argument object")
    return value


@dataclass(frozen=True, slots=True)
class Binding:
    target: str
    operation: str
    body: str
    capability: str
    backend: str
    validate: Callable[[dict], bool]
    version: Callable[[], str]
    bind: Callable[[dict, str], dict]

    def __post_init__(self):
        for value in (self.target, self.operation, self.body, self.capability):
            ident(value)
        if self.backend not in ("api", "mcp", "gui", "hardware", "simulation"):
            raise CompileError("invalid backend")
        if not all(callable(fn) for fn in (self.validate, self.version, self.bind)):
            raise CompileError("invalid binding hooks")


class Registry:
    """Host-owned explicit logical target/operation mapping, sealed before use."""

    def __init__(self):
        self._bindings: dict[tuple[str, str], Binding] = {}
        self._sealed = False

    def register(self, binding: Binding):
        if self._sealed or not isinstance(binding, Binding):
            raise CompileError("registry unavailable")
        key = (binding.target, binding.operation)
        if key in self._bindings or len(self._bindings) >= 256:
            raise CompileError("duplicate or excessive binding")
        self._bindings[key] = binding

    def seal(self):
        self._sealed = True

    def resolve(self, target, operation):
        if not self._sealed:
            raise CompileError("seal registry before compilation")
        try:
            return self._bindings[target, operation]
        except KeyError:
            raise CompileError("unregistered logical capability") from None

    def manifest(self):
        """Metadata only, safe to offer to a planner; no credentials or grants."""
        return [{"target": b.target, "operation": b.operation,
                 "backend": b.backend, "body": b.body}
                for _, b in sorted(self._bindings.items())]


@dataclass(frozen=True, slots=True)
class Step:
    id: str
    target: str
    operation: str
    arguments_json: str
    depends_on: tuple[str, ...]
    body: str
    capability: str
    backend: str


@dataclass(frozen=True, slots=True)
class Plan:
    digest: str
    steps: tuple[Step, ...]


class Compiler:
    def __init__(self, registry: Registry):
        self.registry = registry

    def compile(self, raw: str) -> Plan:
        if type(raw) is not str:
            raise CompileError("IR must be JSON text")
        try:
            if len(raw.encode("utf-8")) > MAX_IR_BYTES:
                raise CompileError("IR exceeds byte budget")
            obj = parse_json(raw)
        except (ValueError, TypeError, RecursionError, UnicodeError):
            raise CompileError("invalid or oversized IR") from None
        if (type(obj) is not dict or set(obj) != {"version", "steps"}
                or type(obj["version"]) is not int or obj["version"] != 1
                or type(obj["steps"]) is not list or not 0 < len(obj["steps"]) <= MAX_STEPS):
            raise CompileError("invalid IR envelope")
        steps: dict[str, Step] = {}
        for entry in obj["steps"]:
            if type(entry) is not dict or set(entry) != {
                    "id", "target", "operation", "arguments", "depends_on"}:
                raise CompileError("invalid step shape")
            sid, target, operation = (ident(entry[key]) for key in ("id", "target", "operation"))
            if sid in steps:
                raise CompileError("duplicate step")
            deps = entry["depends_on"]
            if type(deps) is not list or len(deps) >= MAX_STEPS:
                raise CompileError("invalid dependencies")
            deps = tuple(sorted(ident(dep) for dep in deps))
            if sid in deps or len(set(deps)) != len(deps):
                raise CompileError("duplicate or self dependency")
            binding = self.registry.resolve(target, operation)
            raw_args = canonical(entry["arguments"])
            args = arguments(raw_args)
            try:
                if binding.validate(args) is not True:
                    raise ValueError
            except Exception:
                raise CompileError("arguments rejected by capability schema") from None
            steps[sid] = Step(sid, target, operation, raw_args, deps,
                              binding.body, binding.capability, binding.backend)
        if any(dep not in steps for step in steps.values() for dep in step.depends_on):
            raise CompileError("unknown dependency")
        ordered = []
        finished = set()
        while len(ordered) < len(steps):
            ready = sorted(sid for sid, step in steps.items()
                           if sid not in finished and set(step.depends_on) <= finished)
            if not ready:
                raise CompileError("cyclic action graph")
            for sid in ready:
                ordered.append(steps[sid])
                finished.add(sid)
        # Include resolved effect targets in the digest, not just planner IR.
        serialized = canonical([{
            "id": s.id, "target": s.target, "operation": s.operation,
            "arguments": arguments(s.arguments_json), "depends_on": s.depends_on,
            "body": s.body, "capability": s.capability, "backend": s.backend,
        } for s in ordered])
        return Plan(hashlib.sha256(serialized.encode("utf-8")).hexdigest(), tuple(ordered))


@dataclass(frozen=True, slots=True)
class Review:
    token: str
    run_id: str
    plan_digest: str
    step: Step
    version: str
    epoch: int
    generation: int
    params_json: str
    expires_at: float

    def summary(self):
        # Display actual compiled arguments, never model-written descriptions.
        return {"body": self.step.body, "backend": self.step.backend,
                "target": self.step.target, "operation": self.step.operation,
                "capability": self.step.capability,
                "arguments": arguments(self.params_json),
                "resource_version": self.version, "epoch": self.epoch,
                "plan_digest": self.plan_digest, "step_id": self.step.id}


@dataclass(frozen=True, slots=True)
class Feedback:
    step_id: str
    action_id: str
    status: str
    detail: str


class Execution:
    """Serial, single-use step reviews; stop on any non-verified outcome.

    Plan compilation is pure with respect to external effects. Each step uses
    fresh observation only after approval of the same version. All body epochs
    are frozen for this run. No automatic rollback, retry, or plan resume.
    Only this host may dispatch for these bodies while a run is active.
    """

    def __init__(self, compiler: Compiler, runtime: Runtime, raw_ir: str, *,
                 review_seconds: float = 30, action_seconds: float = 1,
                 event_sink: Callable[[Feedback], None] | None = None):
        for value, maximum in ((review_seconds, 120), (action_seconds, 10)):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= maximum:
                raise ValueError("invalid execution deadline")
        self.plan = compiler.compile(raw_ir)
        self.registry = compiler.registry
        self.runtime = runtime
        self.review_seconds, self.action_seconds = review_seconds, action_seconds
        self.event_sink = event_sink
        self.run_id = uuid.uuid4().hex
        self.generation = 0
        self._epochs = {}
        for step in self.plan.steps:
            if ((step.body, step.capability) not in runtime.adapters
                    or step.body in runtime.paused
                    or runtime.journal.control(step.body) != (runtime.epochs.get(step.body), False)):
                raise CompileError("bound runtime capability unavailable")
            self._epochs[step.body] = runtime.epochs[step.body]
        self._index = 0
        self._review: Review | None = None
        self._applying = False
        self.status = "ready"
        self._feedback: list[Feedback] = []

    @property
    def feedback(self):
        return tuple(self._feedback)

    def _live(self):
        return all(self.runtime.epochs.get(body) == epoch
                   and body not in self.runtime.paused
                   and self.runtime.journal.control(body) == (epoch, False)
                   for body, epoch in self._epochs.items())

    def _binding(self, step):
        return self.registry.resolve(step.target, step.operation)

    def _record(self, step, action_id, status, detail):
        result = Feedback(step.id, action_id, status, detail)
        self._feedback.append(result)
        if self.event_sink:
            try:
                self.event_sink(result)
            except Exception:
                pass
        return result

    def _stop(self, step, detail):
        self._review = None
        self.status = "halted"
        return self._record(step, "", "denied", detail)

    def prepare(self) -> Review:
        if self._applying or self.status not in ("ready", "review"):
            raise ValueError("execution unavailable")
        if not self._live():
            self.status = "halted"
            self._review = None
            raise ValueError("control epoch changed")
        step = self.plan.steps[self._index]
        if self._review:
            if self._review.expires_at <= time.monotonic():
                self._stop(step, "review expired")
                raise ValueError("review expired; replan required")
            return self._review
        binding = self._binding(step)
        try:
            version = binding.version()
            if type(version) is not str or not 0 < len(version) <= 512:
                raise ValueError
            params = binding.bind(arguments(step.arguments_json), version)
            raw = canonical(params)
            arguments(raw)
            cap = self.runtime.adapters[step.body, step.capability]
            if cap.validate(arguments(raw)) is not True:
                raise ValueError
        except Exception:
            self._stop(step, "binding or observation unavailable")
            raise ValueError("binding or observation unavailable") from None
        self._review = Review(uuid.uuid4().hex, self.run_id, self.plan.digest,
                              step, version, self._epochs[step.body], self.generation,
                              raw, time.monotonic() + self.review_seconds)
        self.status = "review"
        return self._review

    def reject(self, token: str):
        if self._review is None or token != self._review.token or self._applying:
            return False
        self._stop(self._review.step, "host rejected step")
        return True

    async def _dispatch_action(self, action):
        return await self.runtime.dispatch(action)

    async def approve(self, token: str) -> Feedback:
        review = self._review
        if review is None or token != review.token or self._applying or self.status != "review":
            return Feedback("", "", "denied", "no matching review")
        self._review = None
        self._applying = True
        step = review.step
        action = None
        grant_key = (step.body, step.capability)
        granted = False
        try:
            if (review.expires_at <= time.monotonic() or review.generation != self.generation
                    or not self._live()):
                return self._stop(step, "stale review or control epoch")
            binding = self._binding(step)
            try:
                same_version = binding.version() == review.version
            except Exception:
                same_version = False
            if not same_version:
                return self._stop(step, "resource version changed")
            if (step.body in self.runtime.active or self.runtime.locks[step.body].locked()
                    or any(body == step.body for body, _ in self.runtime.grants)):
                return self._stop(step, "body busy or existing authority")
            # The exact approved parameters are immutable; never rebind here.
            frame = self.runtime.observe(step.body,
                self.runtime.last_sequence.get(step.body, -1) + 1, review.version)
            action = Action.from_frame(frame, step.capability,
                arguments(review.params_json), ttl=self.action_seconds)
            self.runtime.grant(step.body, step.capability, self.action_seconds)
            granted = True
            receipt = await self._dispatch_action(action)
            if receipt.status != "verified" or not self._live() or review.generation != self.generation:
                self.status = "halted"
                return self._record(step, receipt.action_id, receipt.status, receipt.detail)
            self._index += 1
            self.status = "completed" if self._index == len(self.plan.steps) else "ready"
            return self._record(step, receipt.action_id, receipt.status, receipt.detail)
        except asyncio.CancelledError:
            self.status = "halted"
            self._record(step, action.id if action else "", "interrupted",
                         "inspect action journal; no automatic replay")
            raise
        except Exception:
            self.status = "halted"
            existing = self.runtime.journal.lookup(action.id) if action else None
            return self._record(step, action.id if action else "",
                                existing.status if existing else "denied",
                                "execution fault; inspect action journal")
        finally:
            if granted:
                self.runtime.grants.pop(grant_key, None)
            self._applying = False

    def interrupt(self):
        """Trusted host only. Fence all involved bodies, not just current step."""
        self.generation += 1
        self._review = None
        self.status = "halted"
        errors = []
        for body in self._epochs:
            try:
                self.runtime.takeover(body)
            except Exception:
                errors.append(body)
        if errors:
            raise RuntimeError("one or more body takeover operations failed")
