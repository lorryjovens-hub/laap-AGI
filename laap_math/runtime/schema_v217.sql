CREATE TABLE IF NOT EXISTS mug_research_memory (
 memory_id TEXT PRIMARY KEY, kind TEXT NOT NULL, content TEXT NOT NULL, confidence REAL NOT NULL DEFAULT 0,
 evidence_ids_json TEXT NOT NULL DEFAULT '[]', tags_json TEXT NOT NULL DEFAULT '[]',
 metadata_json TEXT NOT NULL DEFAULT '{}', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mug_memory_kind_created ON mug_research_memory(kind,created_at);
CREATE TABLE IF NOT EXISTS mug_capability_causal_edges (
 edge_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, target_id TEXT NOT NULL, relation TEXT NOT NULL,
 confidence REAL NOT NULL, evidence_ids_json TEXT NOT NULL DEFAULT '[]', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mug_causal_source ON mug_capability_causal_edges(source_id);
CREATE INDEX IF NOT EXISTS idx_mug_causal_target ON mug_capability_causal_edges(target_id);
CREATE TABLE IF NOT EXISTS mug_hypotheses (
 hypothesis_id TEXT PRIMARY KEY, problem_id TEXT NOT NULL, statement TEXT NOT NULL, rationale TEXT NOT NULL,
 priority REAL NOT NULL, falsifier TEXT NOT NULL, source_memory_ids_json TEXT NOT NULL DEFAULT '[]',
 required_evidence_json TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'proposed',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_swarm_tasks (
 task_id TEXT PRIMARY KEY, hypothesis_id TEXT NOT NULL, role TEXT NOT NULL, objective TEXT NOT NULL,
 dependencies_json TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'queued',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
