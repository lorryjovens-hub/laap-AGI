CREATE TABLE IF NOT EXISTS math_research_session (
 session_id TEXT PRIMARY KEY, subject_id TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL, expires_at TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS math_research_job (
 job_id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES math_research_session(session_id),
 query TEXT NOT NULL, status TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL, updated_at TIMESTAMPTZ NOT NULL,
 run_id TEXT, error TEXT);
CREATE INDEX IF NOT EXISTS idx_math_research_job_session_status ON math_research_job(session_id,status,created_at);
CREATE TABLE IF NOT EXISTS math_evidence_bundle (
 bundle_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL,
 bundle_hash TEXT NOT NULL, items_json JSONB NOT NULL);
