"""Hypothesis and counterexample primitives."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Iterable
from .models import EntityType, MathEntity, Status
from .graph import MathematicalUniverseGraph

@dataclass(slots=True)
class Hypothesis:
    id: str
    claim: str
    evidence: list[str] = field(default_factory=list)
    confidence: float = 0.1

@dataclass(slots=True)
class CounterexampleResult:
    found: bool
    witness: str | None = None
    reason: str = ""

class DiscoveryEngine:
    def __init__(self, graph: MathematicalUniverseGraph) -> None:
        self.graph=graph

    def register_hypothesis(self, hypothesis: Hypothesis) -> MathEntity:
        return self.graph.add_entity(MathEntity(
            id=hypothesis.id, type=EntityType.CONJECTURE, name=hypothesis.id,
            statement=hypothesis.claim, status=Status.OPEN,
            metadata={"confidence":hypothesis.confidence,"evidence":hypothesis.evidence},
        ))

    def search_counterexample(self, hypothesis: Hypothesis, candidates: Iterable[object],
                              predicate: Callable[[object], bool]) -> CounterexampleResult:
        for candidate in candidates:
            try:
                if not predicate(candidate):
                    return CounterexampleResult(True, repr(candidate), "predicate failed on candidate")
            except Exception as exc:
                return CounterexampleResult(True, repr(candidate), f"predicate evaluation failed: {exc}")
        return CounterexampleResult(False, reason="no counterexample in search domain")

    def apply_counterexample(self, hypothesis_id: str, result: CounterexampleResult) -> None:
        entity=self.graph.entities[hypothesis_id]
        if result.found:
            entity.status=Status.DISPROVED
            entity.metadata["counterexample"]={"witness":result.witness,"reason":result.reason}
        else:
            entity.metadata["search_result"]=result.reason
