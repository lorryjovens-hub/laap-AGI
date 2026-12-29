"""Deterministic capability routing; no model invocation or permission grant.

Only host-observed available backends are eligible. Latency and cost values
are measured estimates, not benchmark claims. External execution is separate.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Backend:
    name: str
    tier: int
    modalities: frozenset[str]
    local: bool
    available: bool
    latency_ms: float
    cost: float
    runtime: str = "generic"


@dataclass(frozen=True)
class Request:
    modalities: frozenset[str]
    minimum_tier: int
    deadline_ms: float
    budget: float
    local_only: bool = False
    runtime: str | None = None


def _metric(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def route(request: Request, backends: list[Backend]) -> tuple[Backend, ...]:
    """Ordered eligible candidates. Empty means no admissible backend.
    Never relax privacy, capability, deadline or budget for a fallback.
    """
    if (not request.modalities or type(request.minimum_tier) is not int
            or request.minimum_tier < 0 or not _metric(request.deadline_ms)
            or not _metric(request.budget) or type(request.local_only) is not bool):
        raise ValueError("invalid routing constraints")
    names = set()
    candidates = []
    for b in backends:
        if not b.name or b.name in names:
            raise ValueError("duplicate or empty backend")
        names.add(b.name)
        if (type(b.tier) is not int or b.tier < 0 or not _metric(b.latency_ms)
                or not _metric(b.cost) or type(b.local) is not bool
                or type(b.available) is not bool):
            raise ValueError("invalid backend metrics")
        if (b.available and b.tier >= request.minimum_tier
                and request.modalities <= b.modalities
                and (not request.local_only or b.local)
                and (request.runtime is None or request.runtime == b.runtime)
                and b.latency_ms <= request.deadline_ms and b.cost <= request.budget):
            candidates.append(b)
    return tuple(sorted(candidates, key=lambda b: (b.tier, b.cost, b.latency_ms, b.name)))
