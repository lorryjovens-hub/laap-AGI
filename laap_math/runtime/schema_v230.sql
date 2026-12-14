CREATE TABLE IF NOT EXISTS mug_life_discovery_cycles (
    life_id TEXT NOT NULL,
    cycle_id TEXT NOT NULL,
    goal_id TEXT,
    question_id TEXT NOT NULL,
    parent_cycle_id TEXT,
    depth INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(life_id, cycle_id)
);
CREATE INDEX IF NOT EXISTS idx_life_discovery_goal
ON mug_life_discovery_cycles(life_id, goal_id, created_at);
CREATE INDEX IF NOT EXISTS idx_life_discovery_parent
ON mug_life_discovery_cycles(parent_cycle_id);
CREATE TABLE IF NOT EXISTS mug_life_reflection_records (
    reflection_id TEXT PRIMARY KEY,
    life_id TEXT NOT NULL,
    cycle_id TEXT,
    reflection_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_life_reflection_cycle
ON mug_life_reflection_records(life_id, cycle_id, created_at);
