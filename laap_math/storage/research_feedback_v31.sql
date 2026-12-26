CREATE TABLE IF NOT EXISTS math_research_result (
 result_id TEXT PRIMARY KEY,
 job_id TEXT NOT NULL,
 objective_id TEXT NOT NULL,
 candidate_id TEXT NOT NULL,
 kind TEXT NOT NULL,
 summary TEXT NOT NULL DEFAULT '',
 verified BOOLEAN NOT NULL DEFAULT FALSE,
 evidence_ids JSONB NOT NULL DEFAULT '[]',
 failure_id TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_research_result_candidate ON math_research_result(candidate_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_math_research_result_job ON math_research_result(job_id,created_at DESC);
CREATE TABLE IF NOT EXISTS math_research_failure_feedback (
 failure_id TEXT PRIMARY KEY,
 job_id TEXT NOT NULL,
 objective_id TEXT NOT NULL,
 candidate_id TEXT,
 fingerprint TEXT NOT NULL,
 failure_kind TEXT NOT NULL,
 recoverable BOOLEAN NOT NULL,
 message TEXT NOT NULL,
 evidence_ids JSONB NOT NULL DEFAULT '[]',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_failure_feedback_objective ON math_research_failure_feedback(objective_id,fingerprint);
