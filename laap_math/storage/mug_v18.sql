-- V1.8 MUG research-world persistence.
CREATE TABLE IF NOT EXISTS math_mug_revision (
  revision_id TEXT PRIMARY KEY,
  parent_revision_id TEXT,
  graph_hash CHAR(64) NOT NULL,
  mutation_count INTEGER NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_mug_mutation (
  mutation_id TEXT PRIMARY KEY,
  revision_id TEXT NOT NULL REFERENCES math_mug_revision(revision_id),
  actor TEXT NOT NULL,
  mutation_kind TEXT NOT NULL,
  payload JSONB NOT NULL,
  base_revision TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_mug_evidence_link (
  link_id TEXT PRIMARY KEY,
  node_id TEXT NOT NULL,
  evidence_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  trust TEXT NOT NULL,
  content_hash CHAR(64) NOT NULL,
  source_id TEXT,
  source_revision TEXT,
  environment_hash CHAR(64),
  verified BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_mug_evidence_node ON math_mug_evidence_link(node_id);
CREATE TABLE IF NOT EXISTS math_research_trace (
  run_id TEXT NOT NULL,
  sequence INTEGER NOT NULL,
  event_type TEXT NOT NULL,
  payload JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  previous_hash CHAR(64) NOT NULL,
  event_hash CHAR(64) NOT NULL,
  PRIMARY KEY(run_id, sequence)
);
CREATE INDEX IF NOT EXISTS idx_math_research_trace_run ON math_research_trace(run_id, sequence);
CREATE TABLE IF NOT EXISTS math_mug_projection_checkpoint (
  projection_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL,
  source_revision TEXT NOT NULL,
  source_cursor TEXT,
  graph_revision TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
