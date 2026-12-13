CREATE TABLE IF NOT EXISTS mug_rsi_hypotheses (
  hypothesis_id TEXT PRIMARY KEY,
  problem_id TEXT NOT NULL,
  statement TEXT NOT NULL,
  provenance JSONB NOT NULL DEFAULT '[]'::jsonb,
  confidence DOUBLE PRECISION NOT NULL CHECK (confidence BETWEEN 0 AND 1)
);

CREATE TABLE IF NOT EXISTS mug_rsi_experiments (
  experiment_id TEXT PRIMARY KEY,
  hypothesis_id TEXT NOT NULL REFERENCES mug_rsi_hypotheses(hypothesis_id),
  objective TEXT NOT NULL,
  inputs JSONB NOT NULL DEFAULT '{}'::jsonb,
  budget_tokens INTEGER NOT NULL CHECK (budget_tokens >= 0),
  timeout_s DOUBLE PRECISION NOT NULL CHECK (timeout_s > 0)
);

CREATE TABLE IF NOT EXISTS mug_rsi_results (
  result_id TEXT PRIMARY KEY,
  experiment_id TEXT NOT NULL REFERENCES mug_rsi_experiments(experiment_id),
  success BOOLEAN NOT NULL,
  metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
  artifacts JSONB NOT NULL DEFAULT '[]'::jsonb,
  evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
  error TEXT
);

CREATE TABLE IF NOT EXISTS mug_rsi_proposals (
  proposal_id TEXT PRIMARY KEY,
  source_cycle_id TEXT NOT NULL,
  target TEXT NOT NULL,
  change TEXT NOT NULL,
  expected_delta JSONB NOT NULL DEFAULT '{}'::jsonb,
  risk DOUBLE PRECISION NOT NULL CHECK (risk BETWEEN 0 AND 1),
  evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
  gate TEXT NOT NULL CHECK (gate IN ('proposed','executed','verified','rejected'))
);

CREATE TABLE IF NOT EXISTS mug_rsi_cycles (
  cycle_id TEXT PRIMARY KEY,
  problem_id TEXT NOT NULL,
  hypothesis_id TEXT NOT NULL REFERENCES mug_rsi_hypotheses(hypothesis_id),
  experiment_id TEXT NOT NULL REFERENCES mug_rsi_experiments(experiment_id),
  result_id TEXT NOT NULL REFERENCES mug_rsi_results(result_id),
  proposal_id TEXT REFERENCES mug_rsi_proposals(proposal_id),
  parent_trace_hash TEXT NOT NULL,
  trace_hash TEXT NOT NULL UNIQUE,
  gate TEXT NOT NULL CHECK (gate IN ('proposed','executed','verified','rejected')),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_mug_rsi_cycles_problem
  ON mug_rsi_cycles(problem_id, created_at DESC);
