-- Durable research-run event log. Events are append-only at the application layer.
CREATE TABLE IF NOT EXISTS research_run (
    id TEXT PRIMARY KEY,
    problem_id TEXT NOT NULL REFERENCES math_entity(id),
    objective TEXT NOT NULL,
    status TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS research_event (
    run_id TEXT NOT NULL REFERENCES research_run(id) ON DELETE CASCADE,
    sequence BIGINT NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(run_id, sequence)
);
CREATE INDEX IF NOT EXISTS idx_research_event_type ON research_event(event_type);
CREATE INDEX IF NOT EXISTS idx_research_run_problem ON research_run(problem_id);
