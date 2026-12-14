CREATE TABLE IF NOT EXISTS mug_media_sessions (session_id TEXT PRIMARY KEY,life_id TEXT NOT NULL,transport TEXT NOT NULL,status TEXT NOT NULL,tracks_json TEXT NOT NULL,created_at REAL NOT NULL,closed_at REAL);
CREATE TABLE IF NOT EXISTS mug_media_events (event_id TEXT PRIMARY KEY,session_id TEXT NOT NULL,event_type TEXT NOT NULL,sequence INTEGER NOT NULL,timestamp REAL NOT NULL,payload_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_media_sessions_life ON mug_media_sessions(life_id,created_at);
CREATE INDEX IF NOT EXISTS idx_media_events_session ON mug_media_events(session_id,sequence);
