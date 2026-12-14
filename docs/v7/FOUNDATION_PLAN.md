# LAAP V7 — Cognitive Foundation
Status: proposed engineering baseline, not a claim of AGI or subjective experience.

## Architecture and ownership
- laap-AGI: canonical cognitive state, reducer, memory and policy interfaces.
- LAAP protocol repository: versioned identity, event and capability contracts.
- LAAP-Ecosystem: dependency registry, compatibility matrix and integration tests.
- laaper: user-facing client; never authoritative for identity or policy.
- Hardware SDK: device capabilities, local safety interlocks, lease enforcement.
- MUG: evidence, reproducible experiments and formal verification.
- Nexus: replaceable model adapters, later learned state representations.
- Pay: isolated ledger and explicit transaction authorization.
Ownership above is proposed, pending repository audit.

## Work packages
| ID | Deliverable | Acceptance |
|---|---|---|
| P0 | Pin repository revisions, inventory dependencies, licenses, APIs and CI | Every entry has source evidence or unknown status |
| P1 | Versioned cognitive event envelope and deterministic reducer | Replay produces identical state; duplicates and stale writes rejected |
| P2 | Durable event store and snapshots | Crash recovery, optimistic concurrency and migration tests |
| P3 | Model-independent cognition and memory | Matched-budget ablation against tool agent baseline |
| P4 | Device gateway and handoff | Authenticated leases, revocation, offline reconciliation, simulated two-device test |
| P5 | MUG evidence pipeline | Reproducible experiments, isolated Lean checks, provenance |
| P6 | Realtime client | End-to-end voice/vision task with interruption and reconnect |
| P7 | Nexus research | Compare shared representations against modular baseline |
| P8 | Controlled improvement | Sandbox, held-out tests, independent approval and rollback |

## Cognitive contract
State = identity + revision + needs + world beliefs + memory references + goals + evaluation signals.
Observations are evidence, not instructions. Proposals never confer authority.
The runtime commits validated events with expected revision and idempotency key.
Keep private payloads outside shared event envelopes; encrypt storage and transport.
Use explicit schema versions and compatibility tests. No implicit cross-device authority transfer.

## Scientific protocol
Compare A: base model, B: model+tools, C: B+memory, D: C+cognitive kernel, E: D+learning.
Freeze model version, tool access, task split and token/time budget. Use paired seeds and held-out tasks.
Record task success, recall precision, goal retention, latency, cost, unsafe action rate and recovery.
Publish raw traces with sensitive data redacted, confidence intervals and negative results.
Proposed release gate: >= 10 percentage-point task success gain over B on a preregistered suite, with paired 95% CI excluding zero; no critical policy violations in the test suite. Revisit targets before experiments, never after seeing results.

## Security and operations
Default deny, scoped expiring capability grants, separate policy enforcement, human approval for money and production changes. No autonomous privilege escalation or uncontrolled self-deployment.
Track p50/p95 latency, failures, replay divergence, resource budgets and incident recovery.
Use staged releases, immutable artifacts, dependency scanning and rollback rehearsals.

## First 90 days (proposed)
Weeks 1–2: inventory and contract review.
Weeks 3–5: deterministic runtime, storage and replay.
Weeks 6–8: ablation harness and device simulator.
Weeks 9–12: MUG evidence integration and laaper vertical slice.
Nexus large-scale training is deferred until baseline evidence and compute budget exist.

## Merge policy
Do not merge solely on generated code or documentation. Require reviewed diffs, passing CI, compatibility and security tests. Mark unknowns explicitly. Preserve existing interfaces until migration is tested.
