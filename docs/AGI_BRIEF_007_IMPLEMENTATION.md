# AGI brief 007 — evidence-gated execution and cognitive routing

Research input: 2026-12-23 daily AGI brief (recovered recommendation summary, not independently verified research citations).

## Implemented
- Existing CSF Agency lease remains the sole admission mechanism. Planned maps to leased; Executing maps to running; Verifying is a durable receipt stage. Completed requires a host-configured independent verifier returning literal True.
- Evidence binds owner/brain/epoch/task/body/fence, unique receipt and SHA-256 digest. Store references only; no sensitive payload or commands in stream. A digest alone is not proof.
- The verifier MUST query an authenticated external executor receipt store and independently check expected task postconditions, identity, scope, actual outcome and artifact digest. No default trust, no model-controlled verifier.
- Missing/false/error verification yields Unconfirmed. Recovery never re-dispatches; a pending Verifying task blocks migration. No automatic regrant, including after lease expiry.
- Legacy finish(completed) now fails closed. Historical completed rows without verified evidence project as Unconfirmed. Other legacy outcomes are retained for compatibility and are not certified evidence.
- Read-only task_state is scoped to the executing body. Do not publish a completed CSF phase from model text. Existing CSF publish now rejects completed frames with missing task refs or any uncertified task in the same SQLite transaction. The frame schema remains unchanged; preexisting historic frames are not rewritten, and evidence references are not yet carried on the existing CSF wire.
- Deterministic backend selection respects modality, tier, local-only, runtime, cost, latency and observed availability. Runtime labels allow OpenVINO/SYCL/oneAPI inventory without claiming those adapters exist. No implicit fallback outside constraints.

## Integration gates
1. LUMEN/Dive/Laaper: expose read-only task projection through authenticated coordinator endpoint; map Verifying to UI and do not replay after reconnect.
2. Executor: implement independently authenticated receipt verifier for desktop/CLI/MCP/hardware, including revocation and task-specific postcondition checks.
3. Nexus: feed measured provider capabilities and costs into route(), then invoke only a selected authorized provider; separate fallback from action retries.
4. Compute Runtime: implement real discovery and inference benchmarks for OpenVINO, SYCL, oneAPI; runtime labels alone are not drivers.
5. MUG: implement spec -> synthesis -> simulation -> formal/physical verification with tool receipts and evidence-grade provenance; no chip fabrication claimed.
6. LifeKey: enforce explicit scoped grants and revocation through existing device authority, no implicit privilege escalation.

## Validation
Run python -m unittest discover -s tests -p 'test_csf*.py'. Existing CI workflow matches these paths. Tests use synthetic receipts, not real devices. CI and device acceptance must be checked before merge. This branch is stacked on CSF PR #102; do not merge before its base is reviewed.
