CREATE TABLE IF NOT EXISTS math_graph_node (
  canonical_id TEXT PRIMARY KEY,
  record_type TEXT NOT NULL,
  name TEXT NOT NULL,
  statement TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'proposed',
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_graph_edge (
  source_id TEXT NOT NULL REFERENCES math_graph_node(canonical_id) ON DELETE CASCADE,
  relation TEXT NOT NULL,
  target_id TEXT NOT NULL REFERENCES math_graph_node(canonical_id) ON DELETE CASCADE,
  confidence DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  provenance_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(source_id, relation, target_id)
);
CREATE INDEX IF NOT EXISTS idx_math_graph_edge_target ON math_graph_edge(target_id, relation);
CREATE INDEX IF NOT EXISTS idx_math_graph_node_type ON math_graph_node(record_type);
CREATE TABLE IF NOT EXISTS math_graph_conflict (
  id BIGSERIAL PRIMARY KEY,
  canonical_id TEXT NOT NULL,
  conflict_type TEXT NOT NULL,
  details JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_graph_conflict_node ON math_graph_conflict(canonical_id);
CREATE TABLE IF NOT EXISTS math_graph_snapshot (
  snapshot_id UUID PRIMARY KEY,
  node_count BIGINT NOT NULL,
  edge_count BIGINT NOT NULL,
  graph_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
