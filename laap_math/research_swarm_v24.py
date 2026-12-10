"""V2.4 bounded multi-agent mathematical research swarm.

The swarm is an orchestration layer above the V2.1 agent runtime and V1.9 DAG
contracts. Agent outputs remain proposals. Consensus is contextual evidence,
never proof; only the formal verification boundary may establish VERIFIED.
"""
from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
from typing import Any, Awaitable, Callable, Mapping, Protocol

from .research_lab import AgentFinding, ResearchAgentRole


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SwarmTaskState(StrEnum):
    PROPOSED = "proposed"
    READY = "ready"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class SwarmBudget:
    max_tasks: int = 32
    max_parallel: int = 4
    max_agent_calls: int = 32
    max_tool_calls: int = 64
    max_steps: int = 64

    def __post_init__(self) -> None:
        if any(x < 0 for x in (self.max_tasks, self.max_parallel, self.max_agent_calls, self.max_tool_calls, self.max_steps)):
            raise ValueError("swarm budgets must be non-negative")
        if self.max_parallel == 0 and self.max_tasks:
            raise ValueError("max_parallel must be positive when tasks are allowed")


@dataclass(frozen=True)
class SwarmTask:
    task_id: str
    run_id: str
    role: ResearchAgentRole
    objective: str
    dependencies: tuple[str, ...] = ()
    priority: int = 0
    state: SwarmTaskState = SwarmTaskState.PROPOSED
    attempt: int = 0
    payload: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SwarmFinding:
    finding_id: str
    task_id: str
    role: ResearchAgentRole
    summary: str
    evidence_ids: tuple[str, ...] = ()
    confidence: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SwarmLease:
    fingerprint: str
    task_id: str
    owner: str
    acquired_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class SwarmEvidence:
    evidence_id: str
    source: str
    kind: str
    digest: str
    trust: str = "context"
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SwarmConsensus:
    task_id: str
    support: int
    contradiction: int
    confidence: float
    finding_ids: tuple[str, ...]
    status: str = "contextual"


@dataclass(frozen=True)
class SwarmRun:
    run_id: str
    objective: str
    state: str
    budget: SwarmBudget
    created_at: datetime
    completed_at: datetime | None = None
    agent_calls: int = 0
    tool_calls: int = 0
    steps: int = 0
    findings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()


class SwarmAgentExecutor(Protocol):
    async def execute(self, task: SwarmTask, context: str = "") -> AgentFinding | SwarmFinding:
        ...


class SharedEvidenceBus:
    """Append-only in-memory evidence bus; durable persistence is an adapter."""

    def __init__(self) -> None:
        self._items: dict[str, SwarmEvidence] = {}

    def publish(self, evidence: SwarmEvidence) -> None:
        existing = self._items.get(evidence.evidence_id)
        if existing is not None and existing.digest != evidence.digest:
            raise ValueError("evidence_id collision with different digest")
        self._items[evidence.evidence_id] = evidence

    def get(self, evidence_id: str) -> SwarmEvidence | None:
        return self._items.get(evidence_id)

    def all(self) -> tuple[SwarmEvidence, ...]:
        return tuple(self._items[k] for k in sorted(self._items))


class FailureMemory:
    """Failure memory used for routing feedback, never as mathematical truth."""

    def __init__(self) -> None:
        self._failures: dict[str, list[str]] = {}

    def record(self, fingerprint: str, reason: str) -> None:
        self._failures.setdefault(fingerprint, []).append(reason)

    def penalties(self, fingerprint: str) -> tuple[str, ...]:
        return tuple(self._failures.get(fingerprint, ()))


class SwarmLeaseManager:
    """Prevents duplicate work on the same canonical task fingerprint."""

    def __init__(self) -> None:
        self._leases: dict[str, SwarmLease] = {}

    @staticmethod
    def fingerprint(role: ResearchAgentRole, objective: str) -> str:
        raw = f"{role.value}\\n{objective.strip()}".encode()
        return sha256(raw).hexdigest()

    def acquire(self, role: ResearchAgentRole, objective: str, task_id: str, owner: str, ttl_seconds: int = 300) -> SwarmLease | None:
        if ttl_seconds < 1:
            raise ValueError("ttl_seconds must be positive")
        fp = self.fingerprint(role, objective)
        now = _now()
        current = self._leases.get(fp)
        if current is not None and current.expires_at > now and current.task_id != task_id:
            return None
        lease = SwarmLease(fp, task_id, owner, now, now.timestamp() and now.replace(microsecond=now.microsecond))
        lease = replace(lease, expires_at=now.replace(microsecond=now.microsecond) + __import__("datetime").timedelta(seconds=ttl_seconds))
        self._leases[fp] = lease
        return lease

    def release(self, task_id: str) -> None:
        for fp, lease in tuple(self._leases.items()):
            if lease.task_id == task_id:
                self._leases.pop(fp, None)


class SwarmTaskPlanner:
    """Builds the standard explorer→counterexample/literature→proof→formalizer→critic→synthesizer swarm."""

    def build(self, run_id: str, objective: str) -> tuple[SwarmTask, ...]:
        if not objective.strip():
            raise ValueError("objective must not be empty")

        def tid(role: ResearchAgentRole, text: str) -> str:
            return sha256(f"{run_id}\\n{role.value}\\n{text}".encode()).hexdigest()[:24]

        specs = [
            (ResearchAgentRole.EXPLORER, "Map definitions, known results and nearby concepts.", (), 100),
            (ResearchAgentRole.LITERATURE, "Find relevant literature and provenance.", ("explorer",), 80),
            (ResearchAgentRole.COUNTEREXAMPLE, "Search counterexamples, edge cases and obstruction patterns.", ("explorer",), 95),
            (ResearchAgentRole.PROOF, "Develop proof strategies and identify missing lemmas.", ("explorer", "counterexample"), 90),
            (ResearchAgentRole.FORMALIZER, "Translate the strongest proof target into formalizable obligations.", ("proof",), 75),
            (ResearchAgentRole.CRITIC, "Stress-test claims and reconcile evidence conflicts.", ("literature", "counterexample", "formalizer"), 105),
            (ResearchAgentRole.SYNTHESIZER, "Synthesize a research direction without promoting unverified claims.", ("literature", "counterexample", "formalizer", "critic"), 110),
        ]
        by_alias: dict[str, str] = {}
        out: list[SwarmTask] = []
        for role, text, deps, priority in specs:
            task_id = tid(role, text)
            by_alias[role.value] = task_id
            out.append(SwarmTask(task_id, run_id, role, f"{objective}\\n{text}", (), priority))
        return tuple(
            replace(t, dependencies=tuple(by_alias[d] for d in deps))
            for t, (_, _, deps, _) in zip(out, specs)
        )


class ResearchSwarm:
    """Bounded async coordinator with deterministic scheduling and explicit trust boundaries."""

    def __init__(
        self,
        executor: SwarmAgentExecutor,
        budget: SwarmBudget | None = None,
        owner: str = "swarm-coordinator",
        lease_ttl_seconds: int = 300,
    ) -> None:
        self.executor = executor
        self.budget = budget or SwarmBudget()
        self.owner = owner
        self.lease_ttl_seconds = lease_ttl_seconds
        self.tasks: dict[str, SwarmTask] = {}
        self.findings: dict[str, SwarmFinding] = {}
        self.evidence = SharedEvidenceBus()
        self.failure_memory = FailureMemory()
        self.leases = SwarmLeaseManager()
        self.transitions: list[tuple[str, str]] = []
        self.errors: list[str] = []
        self.agent_calls = 0
        self.tool_calls = 0
        self.steps = 0

    @staticmethod
    def _finding(raw: AgentFinding | SwarmFinding, task: SwarmTask) -> SwarmFinding:
        if isinstance(raw, SwarmFinding):
            return raw
        return SwarmFinding(
            raw.finding_id,
            raw.task_id,
            task.role,
            raw.summary,
            tuple(raw.evidence_ids),
            raw.confidence,
            dict(raw.metadata),
        )

    def add_task(self, task: SwarmTask) -> None:
        if len(self.tasks) >= self.budget.max_tasks:
            raise RuntimeError("swarm task budget exhausted")
        if task.task_id in self.tasks:
            raise ValueError(f"duplicate swarm task: {task.task_id}")
        if any(d == task.task_id for d in task.dependencies):
            raise ValueError("task cannot depend on itself")
        self.tasks[task.task_id] = task
        self.transitions.append((task.task_id, task.state.value))

    def _set(self, task: SwarmTask, state: SwarmTaskState, **changes: Any) -> SwarmTask:
        updated = replace(task, state=state, **changes)
        self.tasks[task.task_id] = updated
        self.transitions.append((task.task_id, state.value))
        return updated

    def ready(self) -> tuple[SwarmTask, ...]:
        done = {t.task_id for t in self.tasks.values() if t.state is SwarmTaskState.SUCCEEDED}
        return tuple(sorted(
            (
                t for t in self.tasks.values()
                if t.state in (SwarmTaskState.PROPOSED, SwarmTaskState.READY)
                and all(d in done for d in t.dependencies)
            ),
            key=lambda t: (-t.priority, t.task_id),
        ))

    def _context(self, task: SwarmTask) -> str:
        rows = []
        for dep in task.dependencies:
            dep_task = self.tasks.get(dep)
            if dep_task is None:
                continue
            dep_findings = [f for f in self.findings.values() if f.task_id == dep]
            rows.extend(f"{f.role.value}: {f.summary}" for f in dep_findings)
        failures = self.failure_memory.penalties(
            self.leases.fingerprint(task.role, task.objective)
        )
        if failures:
            rows.append("Prior failure signals: " + " | ".join(failures[-3:]))
        return "\\n".join(rows)

    async def _execute_one(self, task: SwarmTask) -> SwarmFinding | None:
        lease = self.leases.acquire(
            task.role, task.objective, task.task_id, self.owner, self.lease_ttl_seconds
        )
        if lease is None:
            return None
        self._set(task, SwarmTaskState.RUNNING, attempt=task.attempt + 1)
        self.agent_calls += 1
        try:
            raw = self.executor.execute(task, self._context(task))
            if inspect.isawaitable(raw):
                raw = await raw
            finding = self._finding(raw, task)
            if not 0.0 <= finding.confidence <= 1.0:
                raise ValueError("finding confidence must be in [0,1]")
            self.findings[finding.finding_id] = finding
            for evidence_id in finding.evidence_ids:
                if self.evidence.get(evidence_id) is None:
                    self.errors.append(f"unresolved evidence: {evidence_id}")
            self._set(task, SwarmTaskState.SUCCEEDED)
            return finding
        except Exception as exc:
            reason = str(exc)
            fp = self.leases.fingerprint(task.role, task.objective)
            self.failure_memory.record(fp, reason)
            self.errors.append(f"{task.task_id}: {reason}")
            self._set(task, SwarmTaskState.FAILED, payload={**dict(task.payload), "error": reason})
            return None
        finally:
            self.leases.release(task.task_id)

    def block_unreachable(self) -> None:
        changed = True
        while changed:
            changed = False
            for task in tuple(self.tasks.values()):
                if task.state in (
                    SwarmTaskState.SUCCEEDED,
                    SwarmTaskState.FAILED,
                    SwarmTaskState.BLOCKED,
                    SwarmTaskState.CANCELLED,
                ):
                    continue
                if any(
                    self.tasks.get(dep) is not None
                    and self.tasks[dep].state in (
                        SwarmTaskState.FAILED,
                        SwarmTaskState.BLOCKED,
                        SwarmTaskState.CANCELLED,
                    )
                    for dep in task.dependencies
                ):
                    self._set(task, SwarmTaskState.BLOCKED)
                    changed = True

    async def run(self, max_steps: int | None = None) -> SwarmRun:
        limit = self.budget.max_steps if max_steps is None else min(max_steps, self.budget.max_steps)
        while self.steps < limit and self.agent_calls < self.budget.max_agent_calls:
            self.block_unreachable()
            ready = self.ready()
            if not ready:
                break
            slots = min(self.budget.max_parallel, len(ready), self.budget.max_agent_calls - self.agent_calls)
            batch = ready[:slots]
            self.steps += 1
            await asyncio.gather(*(self._execute_one(t) for t in batch))
        state = "succeeded" if any(t.state is SwarmTaskState.SUCCEEDED for t in self.tasks.values()) else "failed"
        if all(t.state in (SwarmTaskState.SUCCEEDED, SwarmTaskState.BLOCKED, SwarmTaskState.CANCELLED, SwarmTaskState.FAILED) for t in self.tasks.values()):
            state = "completed"
        return SwarmRun(
            run_id=next(iter(self.tasks.values())).run_id if self.tasks else "",
            objective="",
            state=state,
            budget=self.budget,
            created_at=_now(),
            agent_calls=self.agent_calls,
            tool_calls=self.tool_calls,
            steps=self.steps,
            findings=tuple(sorted(self.findings)),
            errors=tuple(self.errors),
        )

    def consensus(self, task_id: str) -> SwarmConsensus:
        rows = [f for f in self.findings.values() if f.task_id == task_id]
        if not rows:
            return SwarmConsensus(task_id, 0, 0, 0.0, ())
        support = sum(1 for f in rows if f.confidence >= 0.5)
        contradiction = sum(1 for f in rows if f.confidence < 0.5)
        confidence = sum(f.confidence for f in rows) / len(rows)
        return SwarmConsensus(
            task_id, support, contradiction, confidence,
            tuple(sorted(f.finding_id for f in rows)), "contextual"
        )

    def result(self, run_id: str, objective: str) -> SwarmRun:
        terminal = all(
            t.state in (
                SwarmTaskState.SUCCEEDED,
                SwarmTaskState.FAILED,
                SwarmTaskState.BLOCKED,
                SwarmTaskState.CANCELLED,
            )
            for t in self.tasks.values()
        )
        return SwarmRun(
            run_id=run_id,
            objective=objective,
            state="completed" if terminal else "running",
            budget=self.budget,
            created_at=_now(),
            agent_calls=self.agent_calls,
            tool_calls=self.tool_calls,
            steps=self.steps,
            findings=tuple(sorted(self.findings)),
            errors=tuple(self.errors),
        )
