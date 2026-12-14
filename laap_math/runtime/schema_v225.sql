CREATE TABLE IF NOT EXISTS mug_scientific_cycle_events (event_id TEXT PRIMARY KEY,cycle_id TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL,sequence INTEGER NOT NULL,created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_scientific_dispatches (dispatch_id TEXT PRIMARY KEY,cycle_id TEXT NOT NULL,task_id TEXT NOT NULL,job_id TEXT,role TEXT NOT NULL,status TEXT NOT NULL,payload_json TEXT NOT NULL,created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_science_dispatch_cycle ON mug_scientific_dispatches(cycle_id,sequence);
