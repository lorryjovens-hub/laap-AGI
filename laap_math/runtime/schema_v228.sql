CREATE TABLE IF NOT EXISTS mug_scientific_learning_events (
    learning_id TEXT PRIMARY KEY,
    job_id TEXT,
    cycle_id TEXT,
    hypothesis_id TEXT,
    evidence_id TEXT NOT NULL,
    decision_id TEXT,
    learning_kind TEXT NOT NULL,
    content_json TEXT NOT NULL,
    evidence_digest TEXT NOT NULL,
    trace_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_scientific_learning_cycle ON mug_scientific_learning_events(cycle_id, created_at);
CREATE INDEX IF NOT EXISTS idx_scientific_learning_hypothesis ON mug_scientific_learning_events(hypothesis_id, created_at);
CREATE INDEX IF NOT EXISTS idx_scientific_learning_evidence ON mug_scientific_learning_events(evidence_id, created_at);
