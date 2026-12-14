CREATE TABLE IF NOT EXISTS mug_scientific_executions (execution_id TEXT PRIMARY KEY,task_id TEXT NOT NULL,kind TEXT NOT NULL,status TEXT NOT NULL,artifact_id TEXT,digest TEXT,evidence_json TEXT NOT NULL,created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS mug_scientific_leases (job_id TEXT PRIMARY KEY,worker_id TEXT NOT NULL,expires_at REAL NOT NULL,created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_science_exec_task ON mug_scientific_executions(task_id,created_at);
