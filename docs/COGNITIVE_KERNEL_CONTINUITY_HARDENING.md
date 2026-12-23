# Cognitive kernel continuity — first execution hardening slice

Baseline: 5604260419f6f202cba4766edcfb1483c7178bda (laap-AGI main).

## Implemented
- CentralBrain quarantines assigned/running tasks when the executor disappears.
  The original executor identity is retained. No automatic redispatch; an
  authenticated adapter must reconcile the outcome. The agent_id parameter
  alone is not authentication. Existing trusted completion callers remain
  compatible for assigned/running tasks. Terminal/queued tasks cannot be
  overwritten by completion. Unknown tasks require the original executor ID.
- All required capability IDs must match exactly, with aliases resolved by
  an explicit registry. Substring and partial matches no longer authorize routing.
  Routing is not authorization; the executor still checks grants.
- CognitiveBus checkpoints use same-directory temporary files, fsync and atomic
  replacement under the existing lock. Single writer only; no cross-process
  locking or power-loss directory durability guarantee. Private state stays local.
- CognitiveBusSyncNode no longer logs generated ephemeral credentials. Review
  existing log exposure and rotate affected keys where applicable.

## Boundary and next steps
The scheduler is still in-memory. No distributed exactly-once claim, no live
receipt verification or hardware actuation, no new parallel cognitive kernel.
The Ecosystem TaskJournal reference (PR #7) has a failed prior CI run with
unavailable job logs. Keep the contract and AGI patches separate until verified.
Next: inspect hardware client's existing owned journal, align event and outcome
semantics, implement authenticated receipt verification and durable reconciliation
with a unique authority. Then measure desktop/mobile/edge handoff with crash
injection. Model training must remain opt-in and redacted.

Run: python -m pytest -q tests/test_cognitive_continuity_hardening.py
