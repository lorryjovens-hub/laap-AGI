CREATE TABLE IF NOT EXISTS mug_scientific_cycles (cycle_id TEXT PRIMARY KEY,life_id TEXT NOT NULL,state TEXT NOT NULL,digest TEXT NOT NULL,created_at REAL NOT NULL,updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_scientific_observations (observation_id TEXT PRIMARY KEY,cycle_id TEXT NOT NULL,modality TEXT NOT NULL,timestamp_ms INTEGER NOT NULL,content_ref TEXT NOT NULL,confidence REAL NOT NULL,metadata_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mug_scientific_questions (question_id TEXT PRIMARY KEY,cycle_id TEXT NOT NULL,statement TEXT NOT NULL,domains_json TEXT NOT NULL,source_observation_ids_json TEXT NOT NULL,priority REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_scientific_events (event_id TEXT PRIMARY KEY,cycle_id TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL,created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_science_cycles_life ON mug_scientific_cycles(life_id,created_at);
CREATE INDEX IF NOT EXISTS idx_science_observations_cycle ON mug_scientific_observations(cycle_id,timestamp_ms);
CREATE INDEX IF NOT EXISTS idx_science_questions_cycle ON mug_scientific_questions(cycle_id);
