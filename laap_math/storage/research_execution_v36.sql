CREATE TABLE IF NOT EXISTS math_research_execution (
  execution_id TEXT PRIMARY KEY, job_id TEXT NOT NULL, objective_id TEXT NOT NULL,
  candidate_id TEXT NOT NULL, attempt INTEGER NOT NULL, state TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '', error TEXT, result_kind TEXT,
  verified BOOLEAN NOT NULL DEFAULT FALSE, evidence_ids JSONB NOT NULL DEFAULT '[]',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_execution_job ON math_research_execution(job_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_math_execution_candidate ON math_research_execution(candidate_id, created_at DESC);
CREATE TABLE IF NOT EXISTS math_research_failure_index (
  candidate_id TEXT PRIMARY KEY, failure_count INTEGER NOT NULL DEFAULT 0,
  last_failure_at TIMESTAMPTZ, last_failure_id TEXT
);
