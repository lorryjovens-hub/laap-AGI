CREATE TABLE IF NOT EXISTS math_ai_research_source (
 source_id TEXT PRIMARY KEY, publisher TEXT NOT NULL, name TEXT NOT NULL,
 url TEXT NOT NULL, license TEXT, revision TEXT, fetched_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS math_ai_research_artifact (
 artifact_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES math_ai_research_source(source_id),
 title TEXT NOT NULL, url TEXT NOT NULL, domain TEXT NOT NULL, ai_system TEXT NOT NULL,
 claim_status TEXT NOT NULL, verification_level TEXT NOT NULL, formal_url TEXT,
 source_revision TEXT, tags JSONB NOT NULL DEFAULT '[]', metadata JSONB NOT NULL DEFAULT '{}',
 canonical_id TEXT NOT NULL UNIQUE, raw_sha256 TEXT, ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_ai_artifact_domain ON math_ai_research_artifact(domain);
CREATE INDEX IF NOT EXISTS idx_math_ai_artifact_verification ON math_ai_research_artifact(verification_level);
CREATE INDEX IF NOT EXISTS idx_math_ai_artifact_source_revision ON math_ai_research_artifact(source_id,source_revision);
