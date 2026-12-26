CREATE TABLE IF NOT EXISTS math_research_queue (
 job_id TEXT PRIMARY KEY REFERENCES math_research_job(job_id), available_at TIMESTAMPTZ NOT NULL,
 attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 3, state TEXT NOT NULL DEFAULT 'queued',
 leased_by TEXT, lease_until TIMESTAMPTZ, idempotency_key TEXT UNIQUE, last_error TEXT
);
CREATE INDEX IF NOT EXISTS idx_math_research_queue_claim ON math_research_queue(state,available_at,lease_until);
CREATE TABLE IF NOT EXISTS math_evidence_manifest (
 manifest_hash TEXT PRIMARY KEY, bundle_id TEXT NOT NULL, run_id TEXT NOT NULL, algorithm TEXT NOT NULL,
 signature TEXT NOT NULL, manifest_json JSONB NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_vector_index (
 index_id TEXT PRIMARY KEY, model_id TEXT NOT NULL, model_revision TEXT NOT NULL, dimension INTEGER NOT NULL,
 namespace TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_mug_snapshot (
 snapshot_id TEXT PRIMARY KEY, graph_revision TEXT NOT NULL, graph_hash TEXT NOT NULL,
 node_count BIGINT NOT NULL, edge_count BIGINT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_mug_snapshot_revision ON math_mug_snapshot(graph_revision,created_at DESC);
