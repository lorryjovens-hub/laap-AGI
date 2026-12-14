CREATE TABLE IF NOT EXISTS mug_life_runtime_events (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    life_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    parent_hash TEXT,
    event_hash TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_life_runtime_events_life_sequence
ON mug_life_runtime_events(life_id, sequence);
CREATE INDEX IF NOT EXISTS idx_life_runtime_events_life_time
ON mug_life_runtime_events(life_id, occurred_at);

CREATE TABLE IF NOT EXISTS mug_life_cycles (
    cycle_id TEXT PRIMARY KEY,
    life_id TEXT NOT NULL,
    cycle INTEGER NOT NULL,
    phase TEXT NOT NULL,
    goal TEXT,
    intent_json TEXT,
    authority_json TEXT NOT NULL,
    reflection_json TEXT NOT NULL,
    execution_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_life_cycles_life_cycle
ON mug_life_cycles(life_id, cycle DESC);

ALTER TABLE mug_digital_lives ADD COLUMN state_version INTEGER NOT NULL DEFAULT 1;
