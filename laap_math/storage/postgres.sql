-- LAAP Math V0.4.1 canonical relational schema.
-- pgvector is optional and enabled only when embedding workloads are deployed.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS math_entity (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    name TEXT NOT NULL,
    statement TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS math_edge (
    source_id TEXT NOT NULL REFERENCES math_entity(id) ON DELETE CASCADE,
    relation TEXT NOT NULL,
    target_id TEXT NOT NULL REFERENCES math_entity(id) ON DELETE CASCADE,
    confidence DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    provenance TEXT NOT NULL DEFAULT 'laap',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (source_id, relation, target_id)
);

CREATE INDEX IF NOT EXISTS idx_math_entity_type ON math_entity(entity_type);
CREATE INDEX IF NOT EXISTS idx_math_entity_status ON math_entity(status);
CREATE INDEX IF NOT EXISTS idx_math_edge_target ON math_edge(target_id);
CREATE INDEX IF NOT EXISTS idx_math_entity_metadata ON math_entity USING GIN(metadata);

CREATE TABLE IF NOT EXISTS provenance_record (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_id TEXT REFERENCES math_entity(id) ON DELETE CASCADE,
    source_uri TEXT,
    source_kind TEXT NOT NULL,
    source_hash TEXT,
    license TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    parser_version TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS research_episode (
    id TEXT PRIMARY KEY,
    problem_id TEXT NOT NULL REFERENCES math_entity(id),
    hypothesis_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    experiment_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    counterexample_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    proof_attempt_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    result_id TEXT REFERENCES math_entity(id),
    lessons JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
