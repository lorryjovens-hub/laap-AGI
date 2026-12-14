CREATE TABLE IF NOT EXISTS mug_exploration_questions (question_id TEXT PRIMARY KEY,title TEXT NOT NULL,statement TEXT NOT NULL,domains_json TEXT NOT NULL,methods_json TEXT NOT NULL,priority REAL NOT NULL,status TEXT NOT NULL,parent_id TEXT,metadata_json TEXT NOT NULL,created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_exploration_plans (plan_id TEXT PRIMARY KEY,question_id TEXT NOT NULL,stages_json TEXT NOT NULL,domain_roles_json TEXT NOT NULL,evidence_json TEXT NOT NULL,risks_json TEXT NOT NULL,estimated_compute REAL NOT NULL,created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_exploration_results (result_id TEXT PRIMARY KEY,plan_id TEXT NOT NULL,domain TEXT NOT NULL,claims_json TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,confidence REAL NOT NULL,status TEXT NOT NULL,metadata_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_exploration_questions_status ON mug_exploration_questions(status);
CREATE INDEX IF NOT EXISTS idx_exploration_plans_question ON mug_exploration_plans(question_id);
CREATE INDEX IF NOT EXISTS idx_exploration_results_plan ON mug_exploration_results(plan_id);
