CREATE TABLE IF NOT EXISTS mug_output_requests (
    request_id TEXT PRIMARY KEY,
    life_id TEXT NOT NULL,
    modalities_json TEXT NOT NULL,
    target TEXT NOT NULL,
    status TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_output_requests_life_created
ON mug_output_requests(life_id, created_at DESC);

CREATE TABLE IF NOT EXISTS mug_output_artifacts (
    artifact_id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL,
    modality TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    status TEXT NOT NULL,
    content_json TEXT NOT NULL,
    digest TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(request_id) REFERENCES mug_output_requests(request_id)
);
CREATE INDEX IF NOT EXISTS idx_output_artifacts_request
ON mug_output_artifacts(request_id, created_at DESC);
