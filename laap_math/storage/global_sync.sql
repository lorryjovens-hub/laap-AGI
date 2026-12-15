CREATE TABLE IF NOT EXISTS math_ingestion_checkpoint (
  source_id TEXT PRIMARY KEY REFERENCES math_source(source_id),
  revision TEXT NOT NULL,
  cursor TEXT NOT NULL,
  checkpoint_hash CHAR(64) NOT NULL,
  accepted BIGINT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_ingestion_checkpoint_revision ON math_ingestion_checkpoint(revision);
