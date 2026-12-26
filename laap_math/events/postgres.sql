-- V2.7.1 durable event outbox.
CREATE TABLE IF NOT EXISTS math_event_outbox (
  event_id TEXT PRIMARY KEY,
  event_type TEXT NOT NULL,
  aggregate_id TEXT NOT NULL,
  sequence BIGINT NOT NULL,
  payload JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  correlation_id TEXT,
  causation_id TEXT,
  event_digest CHAR(64) NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  attempts INTEGER NOT NULL DEFAULT 0,
  available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  published_at TIMESTAMPTZ,
  last_error TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_math_event_outbox_aggregate_sequence
  ON math_event_outbox(aggregate_id, sequence);
CREATE INDEX IF NOT EXISTS idx_math_event_outbox_claim
  ON math_event_outbox(status, available_at, event_id);

CREATE TABLE IF NOT EXISTS math_event_consumer_checkpoint (
  consumer_id TEXT PRIMARY KEY,
  last_event_id TEXT,
  last_sequence BIGINT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
