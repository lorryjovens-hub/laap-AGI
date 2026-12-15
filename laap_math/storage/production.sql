CREATE TABLE IF NOT EXISTS math_source (
  source_id TEXT PRIMARY KEY, uri TEXT NOT NULL, source_kind TEXT NOT NULL,
  license TEXT, revision TEXT NOT NULL, parser_version TEXT NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_raw_artifact (
  artifact_hash CHAR(64) PRIMARY KEY, source_id TEXT NOT NULL REFERENCES math_source(source_id),
  source_uri TEXT NOT NULL, source_revision TEXT NOT NULL, media_type TEXT NOT NULL,
  size_bytes BIGINT NOT NULL, object_path TEXT NOT NULL, retrieved_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS math_normalized_record (
  record_hash CHAR(64) PRIMARY KEY, source_id TEXT NOT NULL REFERENCES math_source(source_id),
  external_id TEXT NOT NULL, record_type TEXT NOT NULL, canonical_id TEXT,
  payload JSONB NOT NULL, provenance_hash CHAR(64) NOT NULL, observed_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_math_normalized_canonical ON math_normalized_record(canonical_id);
CREATE INDEX IF NOT EXISTS idx_math_normalized_source_external ON math_normalized_record(source_id, external_id);
CREATE TABLE IF NOT EXISTS math_identity_link (
  canonical_id TEXT NOT NULL, record_hash CHAR(64) NOT NULL REFERENCES math_normalized_record(record_hash),
  confidence DOUBLE PRECISION NOT NULL, method TEXT NOT NULL,
  PRIMARY KEY(canonical_id, record_hash)
);
CREATE TABLE IF NOT EXISTS math_ingestion_run (
  run_id UUID PRIMARY KEY, source_id TEXT NOT NULL REFERENCES math_source(source_id),
  revision TEXT NOT NULL, cursor_before TEXT, cursor_after TEXT,
  fetched INTEGER NOT NULL DEFAULT 0, accepted INTEGER NOT NULL DEFAULT 0,
  duplicates INTEGER NOT NULL DEFAULT 0, errors INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL, started_at TIMESTAMPTZ NOT NULL, finished_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS math_dead_letter (
  id BIGSERIAL PRIMARY KEY, run_id UUID NOT NULL REFERENCES math_ingestion_run(run_id),
  external_id TEXT, error_type TEXT NOT NULL, error_message TEXT NOT NULL,
  payload JSONB, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- V1.1 durable incremental sync state
\i global_sync.sql


-- V1.2/V1.3 canonical graph and intelligence tables
\i graph.sql
\i graph_intelligence.sql


-- V1.4 read-side research intelligence indexes
\i research_api.sql

\i research_execution.sql


-- V1.6 MUG execution, evidence, vector metadata and graph snapshots
\i mug_v16.sql


-- V1.8 MUG research world, evidence and append-only research trace
\i mug_v18.sql


-- V1.9 multi-agent research lab
\i research_lab_v19.sql
\i ai_mathematician_v20.sql
