CREATE TABLE IF NOT EXISTS mug_scholars (
 scholar_id TEXT PRIMARY KEY, name TEXT NOT NULL, affiliation TEXT NOT NULL DEFAULT '',
 fields_json TEXT NOT NULL DEFAULT '[]', roles_json TEXT NOT NULL DEFAULT '[]', agent_id TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_manuscripts (
 manuscript_id TEXT PRIMARY KEY, title TEXT NOT NULL, abstract TEXT NOT NULL, sections_json TEXT NOT NULL,
 evidence_ids_json TEXT NOT NULL DEFAULT '[]', formulas_json TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL,
 authors_json TEXT NOT NULL DEFAULT '[]', keywords_json TEXT NOT NULL DEFAULT '[]', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_impact_assessments (
 discovery_id TEXT PRIMARY KEY, assessment_json TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_research_directions (
 direction_id TEXT PRIMARY KEY, discovery_id TEXT NOT NULL, title TEXT NOT NULL, rationale TEXT NOT NULL,
 priority REAL NOT NULL, prerequisites_json TEXT NOT NULL DEFAULT '[]', falsifier TEXT NOT NULL, expected_impact TEXT NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
