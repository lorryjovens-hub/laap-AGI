CREATE TABLE IF NOT EXISTS mug_life_goals (
 goal_id TEXT PRIMARY KEY, life_id TEXT NOT NULL, title TEXT NOT NULL, level INTEGER NOT NULL,
 parent_id TEXT, priority REAL NOT NULL, status TEXT NOT NULL DEFAULT 'active',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_life_self_models (
 life_id TEXT PRIMARY KEY, identity TEXT NOT NULL, model_json TEXT NOT NULL,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mug_life_reflections (
 reflection_id TEXT PRIMARY KEY, life_id TEXT NOT NULL, cycle INTEGER NOT NULL,
 reflection_json TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_life_goals_parent ON mug_life_goals(life_id,parent_id);
