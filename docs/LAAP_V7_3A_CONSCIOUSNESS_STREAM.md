# LAAP V7.3a — Consciousness Stream 2.0 continuity ledger

## Architecture
Existing ConsciousStream and ConsciousnessHarness continue to model
attention/experience. CognitiveBus owns live cognitive state. UnifiedMemory
owns memory contents. PlanJournal owns durable action status. This new layer
is a historical, read-only projection of selected metadata; it never restores
authority, claims subjective consciousness, or replaces those modules.

```mermaid
flowchart LR
  A[CognitiveBus snapshot] --> E[Continuity bridge]
  B[UnifiedMemory opaque reference] --> F[Event ledger]
  C[PlanJournal checkpoint / receipt] --> E
  D[Trusted body observation metadata] --> F
  E --> F
  F --> G[Hash chain + causal parents]
  G --> H[Bounded historical snapshot]
  H --> I[Future authenticated body handoff]
```

## Contracts
- One operator-selected logical identity per SQLite DB. Version 2 event
  envelope includes identity, contiguous sequence, event ID, event kind,
  source, explicit parent IDs, canonical payload, previous digest and local
  wall-clock timestamp. Ordering uses sequence, not wall-clock.
- Five strictly validated event types: cognition snapshot, opaque memory
  reference, task checkpoint, action receipt, body observation. No raw media,
  free-form prompts, tool grants, review tokens, or credentials.
- Append is transactional; duplicate ID with identical content is idempotent,
  conflict rejected. Causal parents must already exist. Chain verified on open;
  bounded projection deterministically reconstructed by replay.
- Latest bounded metadata projection: 128 memory refs, 64 tasks, 128 receipts,
  64 bodies. Ledger cap 100000 events; host must implement archival/rotation
  before that. Body observation revisions are historical, not live control.
- Bridge pulls authoritative SAC and action records; best-effort projection
  can lag, so re-pull after crash. No dual-write atomicity with PlanJournal.
  Cognitive snapshot strips narrative and attention salience map.
- Snapshot carries digest and chain head, not a portable authority token.
  Hash chain is not a signature, cannot detect full malicious rewrite or
  rollback without external trusted anchor. DB has no encryption or remote
  authentication. Only one trusted writer, no multi-process lease.
- No automatic cognitive state injection, memory access, plan resume, action
  grants, or physical actuator control from historical records.

## Next
V7.3b: authenticated replication envelopes, replay/rollback protection and
explicit body session handoff. LifeKey signing and protected key storage
remain separate gates. Full-package regression and retention policy required.

## Hardening
Body high-water marks are retained for all 64 admitted bodies; a new body beyond the cap is rejected rather than evicting an anti-replay marker. Memory keys are length-prefixed. The pull bridge deduplicates only consecutive equal state for a given run/action; recurring active/suspended/active transitions remain distinct. This is still a historical projection, not a live authorization record.
