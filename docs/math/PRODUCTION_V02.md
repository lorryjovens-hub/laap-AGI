# LAAP Mathematical Research OS — Production V0.2

## Goal
Turn the V0.4 mathematical universe contracts into a durable research substrate without allowing model output to masquerade as mathematical truth.

## This wave
- durable repository boundary with PostgreSQL adapter
- explicit research-run state machine
- append-only research event contract
- permissioned tool registry
- verification gateway with a hard kernel-verification boundary
- provider-neutral observability contract
- CI for Python tests and web build

## Invariants
1. Canonical entities remain the source of truth; indexes and embeddings are derived.
2. Every research run has a stable ID and an auditable event sequence.
3. Agent proposals are never VERIFIED merely because a model produced them.
4. Tool execution requires explicit permissions.
5. KERNEL_VERIFIED is emitted only by a trusted kernel-backed checker.
6. Failed experiments, counterexamples and retracted claims remain first-class research data.
7. Provenance and licensing metadata travel with imported external records.

## Next wave: V0.3
- real model adapters (OpenAI/Anthropic/OpenAI-compatible local endpoints)
- Lean worker sandbox
- durable run/event repository
- ingestion queue and source cursors
- live graph/query API
- authentication, RBAC and tenant isolation
- OpenTelemetry traces/metrics
- reproducible research artifacts and evaluation suite
