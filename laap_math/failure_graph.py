"""Failure Graph: durable memory of research dead ends and negative evidence."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Iterable
from ..identity import make_identity

class FailureKind(StrEnum):
    PROOF_FAILURE="proof_failure"
    FORMALIZATION_FAILURE="formalization_failure"
    COUNTEREXAMPLE="counterexample"
    GENERALIZATION_FAILURE="generalization_failure"
    SEARCH_DEAD_END="search_dead_end"
    TOOL_FAILURE="tool_failure"
    MODEL_FAILURE="model_failure"
    RESOURCE_LIMIT="resource_limit"
    DATA_FAILURE="data_failure"

@dataclass(frozen=True)
class FailureRecord:
    failure_id: str
    kind: FailureKind
    objective_id: str
    hypothesis_id: str | None
    run_id: str | None
    message: str
    fingerprint: str
    recoverable: bool = True
    evidence_ids: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, kind: FailureKind, objective_id: str, message: str, *,
               hypothesis_id: str | None = None, run_id: str | None = None,
               recoverable: bool = True, evidence_ids: tuple[str, ...] = (),
               metadata: dict[str, Any] | None = None) -> "FailureRecord":
        meta=dict(metadata or {})
        fp=make_identity("research", "failure", {
            "kind":kind.value, "objective_id":objective_id,
            "hypothesis_id":hypothesis_id, "message":message,
            "evidence_ids":evidence_ids, "metadata":meta,
        }).digest
        fid=str(make_identity("research", "failure_record", {
            "fingerprint":fp, "run_id":run_id,
        }))
        return cls(fid, kind, objective_id, hypothesis_id, run_id, message, fp,
                   recoverable, evidence_ids, meta)

@dataclass(frozen=True)
class FailureEdge:
    source_failure_id: str
    target_failure_id: str
    relation: str
    weight: float = 1.0

class FailureGraph:
    def __init__(self) -> None:
        self.records: dict[str, FailureRecord]={}
        self.edges: list[FailureEdge]=[]

    def add(self, record: FailureRecord) -> FailureRecord:
        self.records.setdefault(record.failure_id, record)
        return self.records[record.failure_id]

    def link(self, source_failure_id: str, target_failure_id: str, relation: str, weight: float=1.0) -> FailureEdge:
        if source_failure_id not in self.records or target_failure_id not in self.records:
            raise KeyError("both failures must exist before linking")
        if not relation or not 0.0 <= weight <= 1.0:
            raise ValueError("relation is required and weight must be in [0,1]")
        edge=FailureEdge(source_failure_id,target_failure_id,relation,weight)
        if edge not in self.edges:
            self.edges.append(edge)
        return edge

    def similar(self, record: FailureRecord, *, limit: int=20) -> tuple[FailureRecord,...]:
        if limit < 1:
            raise ValueError("limit must be positive")
        candidates=[r for r in self.records.values()
                    if r.fingerprint == record.fingerprint and r.failure_id != record.failure_id]
        return tuple(candidates[:limit])

    def by_objective(self, objective_id: str) -> tuple[FailureRecord,...]:
        return tuple(r for r in self.records.values() if r.objective_id == objective_id)

    def dead_end_signatures(self, objective_id: str) -> frozenset[str]:
        return frozenset(r.fingerprint for r in self.by_objective(objective_id))
