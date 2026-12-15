CREATE TABLE IF NOT EXISTS mug_evidence_decisions (
    decision_id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    job_id TEXT,
    decision TEXT NOT NULL,
    evidence_digest TEXT NOT NULL,
    reasons_json TEXT NOT NULL DEFAULT '[]',
    trace_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mug_evidence_decisions_evidence
ON mug_evidence_decisions(evidence_id, created_at);

CREATE INDEX IF NOT EXISTS idx_mug_evidence_decisions_decision
ON mug_evidence_decisions(decision, created_at);
