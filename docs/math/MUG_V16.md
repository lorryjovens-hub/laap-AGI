# MUG V1.6 — Mathematical Universe Graph Production Platform

V1.6 promotes MUG from a graph structure into a bounded, auditable research substrate.

Architecture:
source federation -> canonical objects -> MUG nodes/edges -> graph snapshots -> research intelligence -> execution queue -> worker -> verifier -> evidence bundle -> signed manifest -> research UI

Guarantees:
- canonical mathematical objects remain authoritative
- graph structure is context, not proof
- Lean kernel evidence is the only path to KERNEL_VERIFIED
- queue state is operational state, never mathematical truth
- vector indexes carry model and revision metadata
- evidence manifests bind bundle hash, environment hashes, source revisions and verifier identities
- visualization returns bounded deterministic tiles
- evaluation gates detect retrieval regressions

V1.6 components:
1. research_queue.py: queue, lease, retry and worker contracts
2. evidence_signing.py: deterministic manifest and HMAC baseline signer
3. vector_index.py: provider-neutral vector contract
4. mug.py: canonical MUG node/edge vocabulary
5. mug_visualization.py: deterministic graph tiles
6. evaluation_runner.py: pass-rate and recall@k gate
7. storage/mug_v16.sql: queue, manifest, vector-index and snapshot tables

Production hardening:
- PostgreSQL SKIP LOCKED worker implementation
- KMS/HSM-backed asymmetric signing
- real vector engine and index lifecycle
- OpenTelemetry exporter
- authentication/RBAC and tenant isolation
- graph snapshot builder with content-addressed manifests
- Next.js MUG visualization
- benchmark suites against real corpus snapshots
