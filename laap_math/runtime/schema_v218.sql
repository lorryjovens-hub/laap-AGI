CREATE TABLE IF NOT EXISTS mug_digital_lives (
 life_id TEXT PRIMARY KEY, phase TEXT NOT NULL, state_json TEXT NOT NULL, goal TEXT,
 world_snapshot_json TEXT NOT NULL DEFAULT '{}', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_life_events (
 event_id TEXT PRIMARY KEY, life_id TEXT NOT NULL, phase TEXT NOT NULL, event_type TEXT NOT NULL,
 payload_json TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_life_signals (
 signal_id TEXT PRIMARY KEY, life_id TEXT NOT NULL, source TEXT NOT NULL, signal_type TEXT NOT NULL,
 content_json TEXT NOT NULL, salience REAL NOT NULL, confidence REAL NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mug_life_events_life_time ON mug_life_events(life_id,created_at);
CREATE INDEX IF NOT EXISTS idx_mug_life_signals_life_time ON mug_life_signals(life_id,created_at);
