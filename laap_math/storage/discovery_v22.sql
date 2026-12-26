CREATE TABLE IF NOT EXISTS math_discovery_candidate (
 candidate_id TEXT PRIMARY KEY, statement TEXT NOT NULL, strategy TEXT NOT NULL, state TEXT NOT NULL,
 source_signals JSONB NOT NULL DEFAULT '[]'::jsonb, provenance JSONB NOT NULL DEFAULT '[]'::jsonb,
 scores JSONB NOT NULL DEFAULT '{}'::jsonb, fingerprint TEXT NOT NULL UNIQUE,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_discovery_candidate_state ON math_discovery_candidate(state);
CREATE TABLE IF NOT EXISTS math_discovery_signal (
 signal_id TEXT PRIMARY KEY, strategy TEXT NOT NULL, subject_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
 description TEXT NOT NULL, strength DOUBLE PRECISION NOT NULL, metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_discovery_decision (
 id BIGSERIAL PRIMARY KEY, candidate_id TEXT NOT NULL REFERENCES math_discovery_candidate(candidate_id),
 action TEXT NOT NULL, rationale TEXT NOT NULL, score DOUBLE PRECISION NOT NULL,
 evidence_ids JSONB NOT NULL DEFAULT '[]'::jsonb, actor TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
