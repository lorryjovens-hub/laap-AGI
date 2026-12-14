from __future__ import annotations
from dataclasses import dataclass
import uuid

@dataclass(frozen=True)
class CapabilityLedgerEntry:
    ledger_id: str
    node_id: str | None
    capability: str
    metric: str
    baseline_score: float
    candidate_score: float
    absolute_delta: float
    relative_delta: float
    confidence: float
    evidence_id: str
    evidence_digest: str
    trace_id: str | None
    decision_id: str

class CapabilityLedger:
    """Append-only capability ledger. Entries require an accepted evidence decision."""
    def __init__(self, db):
        self.db = db

    def append(self, *, node_id, capability, metric, baseline_score, candidate_score,
               absolute_delta, relative_delta, confidence, evidence_id, evidence_digest,
               trace_id, decision_id) -> CapabilityLedgerEntry:
        decision = self.db.execute(
            "SELECT decision FROM mug_evidence_decisions WHERE decision_id=?",
            (decision_id,),
        ).fetchone()
        if not decision or decision["decision"] != "accept":
            raise ValueError("capability ledger requires an accepted evidence decision")
        entry = CapabilityLedgerEntry(
            f"ledger:{uuid.uuid4().hex}", node_id, capability, metric,
            float(baseline_score), float(candidate_score), float(absolute_delta),
            float(relative_delta), float(confidence), evidence_id, evidence_digest,
            trace_id, decision_id,
        )
        self.db.execute(
            """INSERT INTO mug_capability_ledger
            (ledger_id,node_id,capability,metric,baseline_score,candidate_score,absolute_delta,
             relative_delta,confidence,evidence_id,evidence_digest,trace_id,decision_id)
             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            entry.__dict__.values(),
        )
        self.db.commit()
        return entry

    def history(self, node_id=None, limit=100):
        if node_id:
            rows = self.db.execute(
                "SELECT * FROM mug_capability_ledger WHERE node_id=? ORDER BY created_at DESC LIMIT ?",
                (node_id, limit)).fetchall()
        else:
            rows = self.db.execute(
                "SELECT * FROM mug_capability_ledger ORDER BY created_at DESC LIMIT ?",
                (limit,)).fetchall()
        return [dict(r) for r in rows]
