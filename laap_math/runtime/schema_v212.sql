CREATE TABLE IF NOT EXISTS mug_research_jobs (
    job_id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    experiment_id TEXT NOT NULL,
    status TEXT NOT NULL,
    attempt INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    payload_json TEXT NOT NULL,
    result_json TEXT,
    error TEXT,
    lease_owner TEXT,
    lease_expires_at TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mug_research_jobs_status
ON mug_research_jobs(status, created_at);

CREATE TABLE IF NOT EXISTS mug_research_artifacts (
    artifact_id TEXT PRIMARY KEY,
    content_sha256 TEXT NOT NULL UNIQUE,
    size_bytes INTEGER NOT NULL,
    mime_type TEXT NOT NULL,
    storage_uri TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mug_research_identities (
    identity_id TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    public_key TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mug_research_evidence_signatures (
    evidence_id TEXT PRIMARY KEY,
    signer_identity TEXT NOT NULL,
    signature TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mug_runtime_metrics (
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_mug_artifacts_digest
ON mug_research_artifacts(content_sha256);
