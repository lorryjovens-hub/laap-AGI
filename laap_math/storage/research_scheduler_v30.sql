CREATE TABLE IF NOT EXISTS math_research_job (
 job_id TEXT PRIMARY KEY, objective_id TEXT NOT NULL, candidate_id TEXT NOT NULL,
 kind TEXT NOT NULL, task_type TEXT NOT NULL, priority INTEGER NOT NULL,
 dependencies JSONB NOT NULL DEFAULT '[]', model_id TEXT, agent_role TEXT,
 status TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0, budget JSONB NOT NULL DEFAULT '{}',
 rationale JSONB NOT NULL DEFAULT '[]', created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_research_job_ready ON math_research_job(status, priority DESC, job_id);
CREATE INDEX IF NOT EXISTS idx_math_research_job_candidate ON math_research_job(candidate_id);
CREATE TABLE IF NOT EXISTS math_research_lease (
 job_id TEXT PRIMARY KEY REFERENCES math_research_job(job_id),
 owner TEXT NOT NULL, attempt INTEGER NOT NULL, fencing_token BIGINT NOT NULL,
 acquired_at TIMESTAMPTZ NOT NULL DEFAULT now(), expires_at TIMESTAMPTZ NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_math_research_lease_fence ON math_research_lease(job_id, fencing_token);
CREATE TABLE IF NOT EXISTS math_research_scheduler_decision (
 decision_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, frontier_score DOUBLE PRECISION NOT NULL,
 selected_model TEXT, priority INTEGER NOT NULL, rationale JSONB NOT NULL DEFAULT '[]',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
