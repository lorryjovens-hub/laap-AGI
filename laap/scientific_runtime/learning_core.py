from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LearningResult:
    learning_id: str
    memory_id: str
    capability_ledger_id: str | None
    next_hypothesis_id: str | None
    accepted: bool


@dataclass(frozen=True)
class RecursiveDiscoveryPolicy:
    max_depth: int = 3
    max_children: int = 3
    min_priority: float = 0.25

    def validate(self) -> None:
        if not 0 <= self.max_depth <= 32:
            raise ValueError("max_depth must be between 0 and 32")
        if not 1 <= self.max_children <= 16:
            raise ValueError("max_children must be between 1 and 16")
        if not 0 <= self.min_priority <= 1:
            raise ValueError("min_priority must be between 0 and 1")


class ScientificLearningCore:
    """Evidence-gated learning, persistent memory and bounded recursive discovery.

    This is deliberately a control-plane component: it proposes the next research
    step but never executes an external action or mutates production systems.
    """

    def __init__(self, db, capability_ledger, hypothesis_engine, policy=None):
        self.db = db
        self.capability_ledger = capability_ledger
        self.hypothesis_engine = hypothesis_engine
        self.policy = policy or RecursiveDiscoveryPolicy()
        self.policy.validate()

    def persist_memory(self, *, kind: str, content: dict[str, Any],
                       evidence_ids=(), tags=(), confidence: float = 0.0,
                       source_id: str | None = None) -> str:
        if not 0 <= float(confidence) <= 1:
            raise ValueError("confidence must be between 0 and 1")
        memory_id = f"memory:{uuid.uuid4().hex}"
        digest = hashlib.sha256(
            json.dumps(content, sort_keys=True, default=str, separators=(",", ":")).encode()
        ).hexdigest()
        self.db.execute(
            """INSERT INTO mug_scientific_memory
               (memory_id,kind,content_json,confidence,evidence_ids_json,tags_json,
                source_id,content_digest)
               VALUES (?,?,?,?,?,?,?,?)""",
            (memory_id, kind, json.dumps(content, sort_keys=True, default=str),
             float(confidence), json.dumps(list(evidence_ids)),
             json.dumps(list(tags)), source_id, digest),
        )
        self.db.commit()
        return memory_id

    def recall(self, *, query: str | None = None, kind: str | None = None,
               tag: str | None = None, limit: int = 50):
        limit = max(1, min(int(limit), 500))
        clauses, params = [], []
        if kind:
            clauses.append("kind=?")
            params.append(kind)
        if tag:
            clauses.append("EXISTS (SELECT 1 FROM json_each(tags_json) WHERE value=?)")
            params.append(tag)
        if query:
            clauses.append("(content_json LIKE ? OR source_id LIKE ?)")
            q = "%" + query + "%"
            params.extend([q, q])
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self.db.execute(
            f"SELECT * FROM mug_scientific_memory{where} ORDER BY created_at DESC LIMIT ?",
            (*params, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    def record_accepted_evidence(self, evidence: dict[str, Any], decision_id: str):
        if not evidence.get("evidence_id") or not decision_id:
            raise ValueError("accepted evidence requires evidence_id and decision_id")

        metric = evidence.get("metric")
        baseline = evidence.get("baseline_score")
        candidate = evidence.get("candidate_score")
        capability = evidence.get("capability") or evidence.get("benchmark_id")
        ledger_id = None

        # Capability claims are only created when the evidence carries a complete
        # measurable baseline/candidate tuple. Generic evidence never becomes a
        # capability claim merely because it was accepted.
        if metric is not None and baseline is not None and candidate is not None and capability:
            baseline = float(baseline)
            candidate = float(candidate)
            absolute_delta = candidate - baseline
            relative_delta = absolute_delta / baseline if baseline != 0 else 0.0
            confidence = float(evidence.get("confidence", 0.0))
            entry = self.capability_ledger.append(
                node_id=evidence.get("node_id"),
                capability=str(capability),
                metric=str(metric),
                baseline_score=baseline,
                candidate_score=candidate,
                absolute_delta=absolute_delta,
                relative_delta=relative_delta,
                confidence=confidence,
                evidence_id=evidence["evidence_id"],
                evidence_digest=evidence.get("kernel_digest") or evidence.get("artifact_digest", ""),
                trace_id=evidence.get("trace_id"),
                decision_id=decision_id,
            )
            ledger_id = entry.ledger_id

        learning_id = f"learning:{uuid.uuid4().hex}"
        memory_id = self.persist_memory(
            kind="evidence",
            content={
                "evidence_id": evidence["evidence_id"],
                "decision_id": decision_id,
                "cycle_id": evidence.get("cycle_id"),
                "hypothesis_id": evidence.get("hypothesis_id"),
                "job_id": evidence.get("job_id"),
                "metric": metric,
                "capability": capability,
                "ledger_id": ledger_id,
                "kernel_digest": evidence.get("kernel_digest"),
            },
            evidence_ids=(evidence["evidence_id"],),
            tags=("accepted", "scientific-learning"),
            confidence=float(evidence.get("confidence", 1.0)),
            source_id=evidence.get("hypothesis_id"),
        )
        self.db.execute(
            """INSERT INTO mug_scientific_learning_events_v66
               (learning_id,evidence_id,decision_id,memory_id,ledger_id,cycle_id,
                hypothesis_id,learning_kind,trace_id)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (learning_id, evidence["evidence_id"], decision_id, memory_id, ledger_id,
             evidence.get("cycle_id"), evidence.get("hypothesis_id"),
             "accepted_evidence", evidence.get("trace_id")),
        )
        self.db.commit()
        return LearningResult(learning_id, memory_id, ledger_id, None, True)

    def record_failure(self, *, evidence: dict[str, Any], reason: str):
        memory_id = self.persist_memory(
            kind="failure",
            content={
                "evidence_id": evidence.get("evidence_id"),
                "job_id": evidence.get("job_id"),
                "cycle_id": evidence.get("cycle_id"),
                "hypothesis_id": evidence.get("hypothesis_id"),
                "reason": reason,
            },
            evidence_ids=tuple(x for x in (evidence.get("evidence_id"),) if x),
            tags=("failure", "counterexample"),
            confidence=1.0,
            source_id=evidence.get("hypothesis_id"),
        )
        return memory_id

    def propose_next_hypotheses(self, *, problem_id: str, observations=(),
                                gaps=(), cycle_depth: int = 0):
        if cycle_depth >= self.policy.max_depth:
            return []
        memories = self.recall(query=problem_id, limit=32)
        memory_ids = tuple(x["memory_id"] for x in memories)
        failure_text = [
            json.loads(x["content_json"]).get("reason", "")
            for x in memories if x["kind"] in {"failure", "counterexample"}
        ]
        structural_gaps = list(gaps)[:16]
        structural_gaps.extend(
            f"address prior failure: {x}" for x in failure_text[:8] if x
        )
        if not structural_gaps:
            structural_gaps = ["identify a falsifiable mechanism explaining the observed result"]

        hypotheses = self.hypothesis_engine.generate(
            problem_id, list(observations)[:16], structural_gaps, memory_ids
        )
        return [
            h for h in hypotheses
            if h.priority >= self.policy.min_priority
        ][: self.policy.max_children]

    def status(self):
        row = self.db.execute(
            """SELECT
                 COUNT(*) AS memories,
                 SUM(kind='failure') AS failures,
                 SUM(kind='counterexample') AS counterexamples,
                 SUM(kind='evidence') AS evidence
               FROM mug_scientific_memory"""
        ).fetchone()
        return dict(row)
