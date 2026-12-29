# CSF stream v0.1 — reference-only continuity

A single trusted host owns one logical identity, one journal epoch and one
ordered sequence. Bodies observe pages; execution authority is separate.
This is NOT a replacement for the existing per-run UI/evidence journal or
a new memory database. Memory revisions and reference IDs are supplied by
the existing authoritative coordinator; v0.1 does not verify their existence.

- Python: laap_brain.csf_stream (durable SQLite CAS, event retry, owner binding)
- HTTP: POST /v1/csf/read with {epoch, after_seq, limit}, max 64 frames.
  A host-supplied verifier must resolve the bearer credential into VerifiedBody.
  Never trust owner, brain or device identity asserted by a request body.
- Consumers: laap_brain.csf_client; validate the complete page before advancing.
- Pairing: trusted provisioning must provide brain_id, epoch, and scoped read
  credential. Epoch changes require explicit rebind. Do not auto-reset cursors.
- Transport: TLS across devices. Loopback HTTP is only for local development.
  Do not expose legacy Brain API, publish or raw SQLite files to the network.
- Privacy: no prompts, audio, screens, memory bodies, command arguments,
  credentials or raw model output in frames. Resolve references separately
  through scoped, authorized APIs. Do not treat observed task status as proof
  of successful execution; require canonical task receipts.
- Read-only replay: shouldDispatchAction is always false. Action leases,
  approval, cancellation and physical safety are separate execution contracts.
- Durability: SQLite commits use synchronous FULL, sequences are contiguous,
  and CAS prevents conflicting writers. Backup restore needs a separate
  anti-rollback/epoch policy. Journal retention and paging checkpointing
  are not implemented yet.
- Integration: existing CognitiveStateSnapshot is accepted by publish_snapshot.
  The real cognitive coordinator must call it with verified IDs/revisions.
  No background publisher is enabled. HTTP boundary is not mounted on any
  legacy server. Gateway authentication, revocation, live subscription,
  durable consumer checkpoints, device registration and physical tests remain
  required before deployment.

Local tests (from repository root with Python and aiohttp installed):
    python -m unittest discover -s tests -p 'test_csf*.py'

Acceptance: one synthetic identity, two body credentials, same frame IDs and
memory revision across both; wrong owner, stale epoch, duplicate event,
conflicting publish, restart, and a read with zero execution side effects.
