-- V2.0 AI mathematician durable state.
CREATE TABLE IF NOT EXISTS math_mathematician_run (
  run_id TEXT PRIMARY KEY, objective_id TEXT NOT NULL, objective TEXT NOT NULL,
  status TEXT NOT NULL, max_cycles INTEGER NOT NULL, budget JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS math_research_cycle (
  cycle_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES math_mathematician_run(run_id),
  ordinal INTEGER NOT NULL, plan JSONB NOT NULL, status TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(run_id, ordinal)
);
CREATE TABLE IF NOT EXISTS math_research_decision (
  decision_id TEXT PRIMARY KEY, cycle_id TEXT NOT NULL REFERENCES math_research_cycle(cycle_id),
  action TEXT NOT NULL, rationale TEXT NOT NULL, confidence DOUBLE PRECISION NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_math_mathematician_run_status ON math_mathematician_run(status);
CREATE INDEX IF NOT EXISTS idx_math_research_cycle_run ON math_research_cycle(run_id, ordinal);
