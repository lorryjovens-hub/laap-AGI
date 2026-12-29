# CSF V0.2–V0.8 — lifecycle implementation slice

Depends on V0.1. This branch implements reusable mechanisms, not production
deployment. Integrate with the existing private LAAP identity/brain/relay
runtime rather than starting a second authoritative brain.

| Stage | Delivered | Remaining |
|---|---|---|
| 0.2 | BodyAuthority: hash-only read credentials, expiry, rotation, revoke | LAAP ID server verification, trusted enrollment UI, credential delivery |
| 0.3 | CognitivePublisher, opt-in BusBinding, authenticated bounded subscription | attach to actual running CognitiveBus; TLS gateway deployment and load testing |
| 0.4 | MemoryRevision, exact committed-reference lookup | existing five-layer memory store transaction/outbox, migration, authorization |
| 0.5 | Agency: trusted one-shot lease/admission, idempotent terminal receipt | executor-side enforced fence, real approval/cancel/receipt integration |
| 0.6 | Python and Android checkpointed observation | LUMEN/Dive/Laaper live UI, process and device tests |
| 0.7 | companion SDK + compact MCU observer | authenticated LBP wire binding, ESP-IDF and robot acceptance |
| 0.8 | offline freeze, backup, epoch rotation, credential invalidation | external host fencing, full memory/state transfer, disaster recovery drill |

Operational rules:
- Only a trusted server may construct VerifiedBody, after checking owner,
  identity root and device binding against its existing registry. The CSF
  credential is scoped to read-only observation; do not reuse MCP credentials.
- A body must never promote its local checkpoint to authority. Persist the
  validated projection before acknowledging its cursor. One writer per
  checkpoint. Embedded Dive shares LUMEN's owner adapter; standalone
  Dive has an independent observation cursor, not an independent brain.
- Call MemoryRevision.record only after an actual authoritative memory
  commit; a durable outbox must eventually reconcile crashes between stores.
  The CSF revision table contains references, not memory contents.
- Start BusBinding only after memory and identity verification are ready.
  Tick events are coalesced; failures are observable; this is not lossless
  ingestion of arbitrary sensory events. Phase and task refs come from
  trusted coordinator. For mandatory events use an explicit durable publish.
- No read or replay endpoint grants or invokes execution. Lease expiration
  is not proof that an action stopped. A started or uncertain task must
  not be silently reissued. A new physical action still needs local guards.
- Offline cutover: stop publisher, reconcile all leases, freeze old host,
  export journal, separately transfer authoritative memory/identity and
  other cognitive state, externally fence the old host and its executors,
  activate exactly one destination, rotate epoch and issue fresh credentials.
  Never activate duplicate backup copies. No automatic leader election,
  anti-rollback across arbitrary restored backups, or consensus is claimed.
- Serve create_gateway only through a reviewed TLS boundary. No public
  enrollment, write or dispatch route. Never expose the legacy Brain API.

Test command: python -m unittest discover -s tests -p 'test_csf*.py'
