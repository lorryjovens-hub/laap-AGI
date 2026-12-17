# LAAP-MUG V1.0 — independent research infrastructure migration

Status: INTEGRATION CANDIDATE / NOT RELEASED. Owner: LAAP Research Center. Date: 2026-12-17.

## Boundaries
MUG owns research knowledge, hypotheses, formal verification, experimental evidence, scientific memory, capability claims, model routing and scholarly workflows. LAAP owns identity, authorization, embodiment, general cognition and external action. Exchange versioned research requests/results with provenance and evidence grades. Never promote an unverified result into a proven theorem or accepted capability.

## Source inventory
- Baseline: PR #72, head bc048824c048b81f1e9536223aa4513089d59c21 (V3.3 scientific cognition); preserves the #69/#70/#71 ancestor chain.
- Separate stream: PR #60, head 6ac4f3a19c9d8c19cdf35ff82f785bfcdb950626 (V3.6 math research OS + web V0.4). Compared to #72: diverged, 237 ahead and 204 behind in the #72 direction; reconcile by file and contract, not by version number.
- Main: #72 comparison 542 ahead, 50 behind. Reconcile upstream changes, preserve source history and review any CLA files separately. Do not copy signatures or bypass contributor checks.
- PR #94 (research center charter): 3a00aedd8af75a865285ada78de8c5bdaf30cdea.
- PR #97 (tensor geometry): 70cc3fa784fc3ce0f0d73f628478cd2ef5be3822; separate experimental module, no theorem claims.
- PR #93, 0955043abd4c6a978883f6225e9e5cd7247e2530, is a descendant of #72 (278 commits ahead). Extract only scientific discovery/contract changes from #73–#93 after dependency audit; do not move LAAP device, identity and realtime media ownership into MUG.
- Additional candidates #51/#52 (merged to stack bases), #65/#66 (66 merged to stack base), #68 (conflict), #69/#70/#71/#72. Check ancestry and missing files before declaring full coverage.

## Known CI failures
- #69: Python pytest, web build, Lean toolchain/mathlib pin verification. CLA passed.
- #72: Python pytest, web build, CLA.
- #97: CLA; no math CI run observed for inspected SHA.
- Actual failure logs and fixes must be evaluated individually, then run combined checks at the exact candidate SHA. Do not disable required jobs or alter CLA attestations.

## Next-phase implementation order
1. Reconcile #60 and baseline via an integration PR. Retain tests and migrations from both branches. Resolve overlapping APIs, data schemas and version definitions explicitly.
2. Reconcile main and #94; import #97 only after CLA clearance and experimental verification. Review #73–#93 for MUG-owned changes and record provenance.
3. Produce an audited dependency map and extraction allowlist. Include frontend, backend, formal tools, migrations, tests, docs, build config and license notices; exclude secrets, unrelated application code and generated artifacts. Preserve source refs and commit mappings.
4. Create private LAAP-MUG via authorized GitHub UI/CLI; transfer only audited paths with history, not the entire LAAP repository. Establish LAAP protocol adapter instead of cyclic dependencies.
5. Validate installation and migration, frontend typecheck/build, Python unit/integration tests, pinned Lean/mathlib proof checking, sandbox isolation, real research API+database roundtrip, evidence replay, and deployment smoke tests on clean runner. Use fail-closed semantics for unavailable proof tools.
6. Protect main; release only when all required checks pass and artifacts are tied to exact SHA. Record rollback procedure and deployment evidence.

## V1.1 development
- P0 unified research command/event contract: schema version, research ID, trace ID, source revision, idempotency key, evidence class.
- P1 durable research jobs: leases, retries, cancellation, artifacts, deterministic replay.
- P2 model gateway: capability registry, provider adapters, budget/rate limits and provenance; no fabricated provider integration.
- P3 formal verification: pinned Lean environment, sandbox, time/memory limits, actual verifier result and dependency fingerprint.
- P4 research workbench: live queue/health, graph, evidence inspection, researcher collaboration and reproducible publication.
- P5 research-to-engineering bridge: accepted evidence -> capability ledger -> validated experiment -> LAAP adapter, gated by review.

Release gate: all source items reconciled or explicitly excluded by owner, no open blockers, clean CI and reproducible smoke evidence. A branch or draft PR is not a release.
