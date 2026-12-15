CREATE TABLE IF NOT EXISTS math_proof_artifact (artifact_id TEXT PRIMARY KEY,title TEXT NOT NULL,source_id TEXT NOT NULL,source_revision TEXT,formal_system TEXT,formal_url TEXT,text_sha256 TEXT NOT NULL,metadata JSONB NOT NULL DEFAULT '{}',ingested_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS math_proof_claim (claim_id TEXT PRIMARY KEY,artifact_id TEXT NOT NULL REFERENCES math_proof_artifact(artifact_id),statement TEXT NOT NULL,kind TEXT NOT NULL,claim_order INTEGER NOT NULL,parent_claim_id TEXT,confidence DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS math_proof_node (node_id TEXT PRIMARY KEY,artifact_id TEXT NOT NULL REFERENCES math_proof_artifact(artifact_id),kind TEXT NOT NULL,text TEXT NOT NULL,node_order INTEGER NOT NULL,claim_id TEXT,metadata JSONB NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS math_proof_edge (source_node TEXT NOT NULL,target_node TEXT NOT NULL,relation TEXT NOT NULL,weight DOUBLE PRECISION NOT NULL,PRIMARY KEY(source_node,target_node,relation));
CREATE TABLE IF NOT EXISTS math_proof_pattern (pattern_id TEXT PRIMARY KEY,artifact_id TEXT NOT NULL REFERENCES math_proof_artifact(artifact_id),strategies JSONB NOT NULL,techniques JSONB NOT NULL,node_count INTEGER NOT NULL,edge_count INTEGER NOT NULL,confidence DOUBLE PRECISION NOT NULL,rationale JSONB NOT NULL,fingerprint TEXT NOT NULL UNIQUE);
CREATE INDEX IF NOT EXISTS idx_math_proof_claim_artifact ON math_proof_claim(artifact_id);
CREATE INDEX IF NOT EXISTS idx_math_proof_node_artifact ON math_proof_node(artifact_id);
CREATE INDEX IF NOT EXISTS idx_math_proof_edge_target ON math_proof_edge(target_node);
CREATE INDEX IF NOT EXISTS idx_math_proof_pattern_fingerprint ON math_proof_pattern(fingerprint);
