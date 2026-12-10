CREATE TABLE IF NOT EXISTS math_benchmark_suite (
 suite_id TEXT PRIMARY KEY, corpus_revision TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_benchmark_case (
 case_id TEXT PRIMARY KEY, suite_id TEXT NOT NULL REFERENCES math_benchmark_suite(suite_id),
 kind TEXT NOT NULL, prompt TEXT NOT NULL, expected JSONB NOT NULL DEFAULT '[]'::jsonb,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE IF NOT EXISTS math_benchmark_run (
 run_id BIGSERIAL PRIMARY KEY, suite_id TEXT NOT NULL REFERENCES math_benchmark_suite(suite_id),
 corpus_revision TEXT NOT NULL, cases INTEGER NOT NULL, passed INTEGER NOT NULL,
 pass_rate DOUBLE PRECISION NOT NULL, recall_at_k DOUBLE PRECISION NOT NULL,
 mean_score DOUBLE PRECISION NOT NULL, regression_ok BOOLEAN NOT NULL,
 result_digest TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_benchmark_run_suite ON math_benchmark_run(suite_id,created_at DESC);
