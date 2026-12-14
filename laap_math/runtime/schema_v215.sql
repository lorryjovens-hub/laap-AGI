CREATE TABLE IF NOT EXISTS mug_capability_ledger (
    ledger_id TEXT PRIMARY KEY,
    node_id TEXT,
    capability TEXT NOT NULL,
    metric TEXT NOT NULL,
    baseline_score REAL NOT NULL,
    candidate_score REAL NOT NULL,
    absolute_delta REAL NOT NULL,
    relative_delta REAL NOT NULL,
    confidence REAL NOT NULL,
    evidence_id TEXT NOT NULL,
    evidence_digest TEXT NOT NULL,
    trace_id TEXT,
    decision_id TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_capability_ledger_node_created ON mug_capability_ledger(node_id, created_at);
CREATE INDEX IF NOT EXISTS idx_capability_ledger_evidence ON mug_capability_ledger(evidence_id, created_at);
CREATE INDEX IF NOT EXISTS idx_capability_ledger_capability ON mug_capability_ledger(capability, metric, created_at);
