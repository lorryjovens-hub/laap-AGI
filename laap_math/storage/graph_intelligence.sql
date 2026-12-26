CREATE TABLE IF NOT EXISTS math_graph_change (
  sequence BIGSERIAL PRIMARY KEY,
  operation TEXT NOT NULL,
  object_id TEXT NOT NULL,
  payload_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_graph_change_object ON math_graph_change(object_id, sequence);
CREATE INDEX IF NOT EXISTS idx_math_graph_change_created ON math_graph_change(created_at);
