# LAAP V6.4 — End-to-End Scientific Discovery

V6.4 consolidates the existing LAAP/MUG runtime instead of adding a parallel research stack.

## Unified path
Real World → Realtime Media Fabric → Multimodal Perception → Digital Research Life → MUG Scientific Brain → Hypothesis → Research Swarm → ResearchJobQueue → Worker Fabric → Scientific Adapter → Artifact Store → Evidence Kernel → Capability Ledger → Scientific Memory → Multimodal Output → Real World.

## Production worker boundary
Real scientific execution is explicitly injected through ProductionWorkerRegistry. The default deterministic executor is reference-only and can never be promoted as scientific evidence.

Supported adapter contracts:
- Lean kernel verification through the existing immutable-image LeanWorker.
- Benchmark execution through the existing BenchmarkRunner.
- Simulation execution through an injected isolated backend.
- General scientific execution through an injected callable backend.

## End-to-end discovery cycle
A discovery cycle creates falsifiable hypotheses, expands them into specialist tasks, and enqueues durable Research Jobs. Worker execution remains behind the existing sandbox, artifact, Evidence Kernel, and capability boundaries.

## Invariants
1. Reference executors cannot create scientific claims.
2. Workers cannot enable network access implicitly.
3. Scientific evidence requires reproducibility anchors.
4. Capability promotion remains downstream of accepted evidence.
5. Device/production mutation remains outside the scientific worker contract.
6. ResearchStore remains the integration/control-plane boundary.
