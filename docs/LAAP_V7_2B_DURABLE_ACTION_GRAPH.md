# V7.2b — Durable semantic action graph

A single SQLite database links plan step reservations to the existing action
journal. Reservation and terminal updates are transactional. Verified progress
survives a restart; pending actions become unknown. No automatic replay.
A host explicitly resumes the exact compiled digest with fresh control epochs
and fresh per-step approvals. Reconciled effect observation alone is insufficient:
a separate trusted postcondition attestation is required before skipping an
unknown step. No-effect/compensated outcomes require a new plan. No raw IR,
arguments, grants, or review tokens are stored; retain original IR securely.
Plan state is inspectable with checkpoint(run_id). One live owner per database;
no distributed lock or encrypted storage. No rollback of external effects.
A crashed completed step is reconstructed from the authoritative journal;
the system does not guarantee exactly-once external effects.
