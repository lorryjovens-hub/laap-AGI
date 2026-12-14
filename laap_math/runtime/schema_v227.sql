CREATE TABLE IF NOT EXISTS mug_scientific_discovery_cycles (
    cycle_id TEXT PRIMARY KEY,
    question_id TEXT NOT NULL,
    status TEXT NOT NULL,
    hypothesis_ids_json TEXT NOT NULL DEFAULT '[]',
    job_ids_json TEXT NOT NULL DEFAULT '[]',
    observations_json TEXT NOT NULL DEFAULT '[]',
    gaps_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_scientific_cycles_question ON mug_scientific_discovery_cycles(question_id, created_at);
CREATE INDEX IF NOT EXISTS idx_scientific_cycles_status ON mug_scientific_discovery_cycles(status, created_at);
