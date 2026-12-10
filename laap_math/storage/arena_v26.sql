CREATE TABLE IF NOT EXISTS math_arena_participant (
 participant_id TEXT PRIMARY KEY, display_name TEXT NOT NULL, kind TEXT NOT NULL, country_code TEXT);
CREATE TABLE IF NOT EXISTS math_arena_problem (
 problem_id TEXT PRIMARY KEY, title TEXT NOT NULL, statement TEXT NOT NULL, domain TEXT NOT NULL,
 status TEXT NOT NULL, verification_contract TEXT NOT NULL, bounty_cents BIGINT NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS math_arena_contribution (
 contribution_id TEXT PRIMARY KEY, problem_id TEXT NOT NULL REFERENCES math_arena_problem(problem_id),
 author_id TEXT NOT NULL REFERENCES math_arena_participant(participant_id), kind TEXT NOT NULL,
 content_hash TEXT NOT NULL, status TEXT NOT NULL, verification_ref TEXT);
CREATE TABLE IF NOT EXISTS math_arena_live_event (
 event_id TEXT PRIMARY KEY, problem_id TEXT NOT NULL, actor_id TEXT NOT NULL,
 sequence BIGINT NOT NULL, kind TEXT NOT NULL, payload JSONB NOT NULL DEFAULT '{}'::jsonb,
 UNIQUE(problem_id,sequence));
CREATE TABLE IF NOT EXISTS math_arena_sponsorship (
 sponsorship_id TEXT PRIMARY KEY, problem_id TEXT NOT NULL REFERENCES math_arena_problem(problem_id),
 sponsor_id TEXT NOT NULL REFERENCES math_arena_participant(participant_id),
 amount_cents BIGINT NOT NULL, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS math_arena_award (
 award_id TEXT PRIMARY KEY, title TEXT NOT NULL, year INTEGER NOT NULL,
 recipient_ids JSONB NOT NULL, evidence_refs JSONB NOT NULL);
