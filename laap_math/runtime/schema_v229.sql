CREATE TABLE IF NOT EXISTS mug_scientific_memory (
    memory_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    content_json TEXT NOT NULL,
    confidence REAL NOT NULL,
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    tags_json TEXT NOT NULL DEFAULT '[]',
    source_id TEXT,
    content_digest TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_scientific_memory_kind_created
ON mug_scientific_memory(kind, created_at);
CREATE INDEX IF NOT EXISTS idx_scientific_memory_source
ON mug_scientific_memory(source_id, created_at);
CREATE INDEX IF NOT EXISTS idx_scientific_memory_digest
ON mug_scientific_memory(content_digest);

CREATE TABLE IF NOT EXISTS mug_scientific_learning_events_v66 (
    learning_id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    decision_id TEXT NOT NULL,
    memory_id TEXT NOT NULL,
    ledger_id TEXT,
    cycle_id TEXT,
    hypothesis_id TEXT,
    learning_kind TEXT NOT NULL,
    trace_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_v66_learning_cycle
ON mug_scientific_learning_events_v66(cycle_id, created_at);
CREATE INDEX IF NOT EXISTS idx_v66_learning_hypothesis
ON mug_scientific_learning_events_v66(hypothesis_id, created_at);

CREATE TABLE IF NOT EXISTS mug_scientific_discovery_links (
    parent_cycle_id TEXT NOT NULL,
    child_cycle_id TEXT NOT NULL,
    parent_hypothesis_id TEXT,
    child_hypothesis_id TEXT,
    depth INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(parent_cycle_id, child_cycle_id)
);
CREATE INDEX IF NOT EXISTS idx_discovery_links_child
ON mug_scientific_discovery_links(child_cycle_id);
