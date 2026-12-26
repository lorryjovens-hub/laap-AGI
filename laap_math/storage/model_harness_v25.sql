CREATE TABLE IF NOT EXISTS math_model_registry (
 model_id TEXT PRIMARY KEY, provider TEXT NOT NULL, capability JSONB NOT NULL,
 cost_class TEXT NOT NULL DEFAULT 'unknown', metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_model_invocation (
 invocation_id TEXT PRIMARY KEY, model_id TEXT NOT NULL REFERENCES math_model_registry(model_id),
 task_type TEXT NOT NULL, formal_system TEXT, input_tokens INTEGER NOT NULL DEFAULT 0,
 output_tokens INTEGER NOT NULL DEFAULT 0, latency_ms DOUBLE PRECISION NOT NULL DEFAULT 0,
 status TEXT NOT NULL, verification_status TEXT NOT NULL DEFAULT 'not_verified',
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_model_invocation_model_time ON math_model_invocation(model_id,created_at DESC);
