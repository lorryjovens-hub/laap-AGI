-- V2.8 experiment + failure graph persistence.
CREATE TABLE IF NOT EXISTS math_experiment_spec (
  spec_id TEXT PRIMARY KEY,
  objective_id TEXT NOT NULL,
  hypothesis_id TEXT,
  kind TEXT NOT NULL,
  operation TEXT NOT NULL,
  parameters JSONB NOT NULL,
  seed BIGINT,
  tool_id TEXT NOT NULL,
  tool_version TEXT NOT NULL,
  environment_hash CHAR(64),
  timeout_seconds DOUBLE PRECISION NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_experiment_spec_objective ON math_experiment_spec(objective_id);

CREATE TABLE IF NOT EXISTS math_experiment_run (
  run_id TEXT PRIMARY KEY,
  spec_id TEXT NOT NULL REFERENCES math_experiment_spec(spec_id),
  status TEXT NOT NULL,
  started_at TIMESTAMPTZ NOT NULL,
  finished_at TIMESTAMPTZ,
  observations JSONB NOT NULL DEFAULT '[]'::jsonb,
  error TEXT,
  result_hash CHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_math_experiment_run_spec ON math_experiment_run(spec_id);

CREATE TABLE IF NOT EXISTS math_failure_record (
  failure_id TEXT PRIMARY KEY,
  fingerprint CHAR(64) NOT NULL,
  kind TEXT NOT NULL,
  objective_id TEXT NOT NULL,
  hypothesis_id TEXT,
  run_id TEXT,
  message TEXT NOT NULL,
  recoverable BOOLEAN NOT NULL DEFAULT TRUE,
  evidence_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_failure_objective ON math_failure_record(objective_id);
CREATE INDEX IF NOT EXISTS idx_math_failure_fingerprint ON math_failure_record(fingerprint);

CREATE TABLE IF NOT EXISTS math_failure_edge (
  source_failure_id TEXT NOT NULL REFERENCES math_failure_record(failure_id),
  target_failure_id TEXT NOT NULL REFERENCES math_failure_record(failure_id),
  relation TEXT NOT NULL,
  weight DOUBLE PRECISION NOT NULL,
  PRIMARY KEY(source_failure_id,target_failure_id,relation)
);
