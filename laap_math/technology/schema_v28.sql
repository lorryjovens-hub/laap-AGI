CREATE TABLE IF NOT EXISTS mug_technology_mechanisms (
  mechanism_id TEXT PRIMARY KEY,
  insight_id TEXT NOT NULL,
  statement TEXT NOT NULL,
  engineering_levers JSONB NOT NULL DEFAULT '[]'::jsonb,
  provenance JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS mug_technology_hypotheses (
  hypothesis_id TEXT PRIMARY KEY,
  mechanism_id TEXT NOT NULL REFERENCES mug_technology_mechanisms(mechanism_id),
  target_system TEXT NOT NULL,
  algorithmic_change TEXT NOT NULL,
  baseline TEXT NOT NULL,
  primary_metric TEXT NOT NULL,
  expected_delta DOUBLE PRECISION NOT NULL CHECK (expected_delta BETWEEN 0 AND 1),
  risk DOUBLE PRECISION NOT NULL CHECK (risk BETWEEN 0 AND 1)
);

CREATE TABLE IF NOT EXISTS mug_technology_benchmarks (
  benchmark_id TEXT PRIMARY KEY,
  hypothesis_id TEXT NOT NULL REFERENCES mug_technology_hypotheses(hypothesis_id),
  baseline_config JSONB NOT NULL,
  candidate_config JSONB NOT NULL,
  metric TEXT NOT NULL,
  seeds JSONB NOT NULL DEFAULT '[0,1,2]'::jsonb,
  budget JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS mug_technology_results (
  benchmark_id TEXT PRIMARY KEY REFERENCES mug_technology_benchmarks(benchmark_id),
  baseline_score DOUBLE PRECISION NOT NULL,
  candidate_score DOUBLE PRECISION NOT NULL,
  metric TEXT NOT NULL,
  seed_scores JSONB NOT NULL DEFAULT '[]'::jsonb,
  evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS mug_technology_capability_delta (
  benchmark_id TEXT PRIMARY KEY REFERENCES mug_technology_results(benchmark_id),
  metric TEXT NOT NULL,
  absolute_delta DOUBLE PRECISION NOT NULL,
  relative_delta DOUBLE PRECISION NOT NULL,
  confidence DOUBLE PRECISION NOT NULL CHECK (confidence BETWEEN 0 AND 1),
  evidence_refs JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS mug_technology_cycles (
  cycle_id TEXT PRIMARY KEY,
  insight_id TEXT NOT NULL,
  mechanism_id TEXT NOT NULL,
  hypothesis_id TEXT NOT NULL,
  benchmark_id TEXT NOT NULL,
  stage TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
