-- V1.9 multi-agent research lab state.
CREATE TABLE IF NOT EXISTS math_research_lab_task (
  task_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL,
  role TEXT NOT NULL,
  objective TEXT NOT NULL,
  dependencies JSONB NOT NULL,
  state TEXT NOT NULL,
  priority INTEGER NOT NULL DEFAULT 0,
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_lab_task_run_state ON math_research_lab_task(run_id,state);
CREATE TABLE IF NOT EXISTS math_research_lab_finding (
  finding_id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES math_research_lab_task(task_id),
  kind TEXT NOT NULL,
  summary TEXT NOT NULL,
  evidence_ids JSONB NOT NULL,
  confidence DOUBLE PRECISION NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_lab_finding_task ON math_research_lab_finding(task_id);
