CREATE TABLE IF NOT EXISTS mug_runtime_events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    stage TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    trace_id TEXT NOT NULL,
    parent_event_id TEXT,
    parent_hash TEXT,
    event_hash TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_runtime_events_trace ON mug_runtime_events(trace_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_runtime_events_subject ON mug_runtime_events(subject_id, occurred_at);
