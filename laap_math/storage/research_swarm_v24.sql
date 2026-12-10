CREATE TABLE IF NOT EXISTS math_swarm_run (
 run_id TEXT PRIMARY KEY, objective TEXT NOT NULL, state TEXT NOT NULL,
 budget JSONB NOT NULL DEFAULT '{}'::jsonb, agent_calls INTEGER NOT NULL DEFAULT 0,
 tool_calls INTEGER NOT NULL DEFAULT 0, steps INTEGER NOT NULL DEFAULT 0,
 findings JSONB NOT NULL DEFAULT '[]'::jsonb, errors JSONB NOT NULL DEFAULT '[]'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), completed_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS math_swarm_task (
 task_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES math_swarm_run(run_id) ON DELETE CASCADE,
 role TEXT NOT NULL, objective TEXT NOT NULL, dependencies JSONB NOT NULL DEFAULT '[]'::jsonb,
 priority INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0,
 payload JSONB NOT NULL DEFAULT '{}'::jsonb, updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_swarm_task_run_state ON math_swarm_task(run_id,state,priority DESC);
CREATE TABLE IF NOT EXISTS math_swarm_finding (
 finding_id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES math_swarm_task(task_id) ON DELETE CASCADE,
 role TEXT NOT NULL, summary TEXT NOT NULL, evidence_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
 confidence DOUBLE PRECISION NOT NULL, metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_swarm_finding_task ON math_swarm_finding(task_id);
CREATE TABLE IF NOT EXISTS math_swarm_lease (
 fingerprint TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES math_swarm_task(task_id) ON DELETE CASCADE,
 owner TEXT NOT NULL, acquired_at TIMESTAMPTZ NOT NULL, expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_math_swarm_lease_expiry ON math_swarm_lease(expires_at);
CREATE TABLE IF NOT EXISTS math_swarm_evidence (
 evidence_id TEXT PRIMARY KEY, source TEXT NOT NULL, kind TEXT NOT NULL, digest TEXT NOT NULL,
 trust TEXT NOT NULL DEFAULT 'context', metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_swarm_evidence_digest ON math_swarm_evidence(digest);
