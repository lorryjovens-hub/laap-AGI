# MUG V3.0 — Research Scheduler & Execution Plane

V3.0 turns the Mathematical Research OS into a bounded execution plane.

Frontier -> Scheduler -> Model Fabric -> Swarm DAG -> Queue/Lease -> Tools/Lean/Experiments -> Evidence -> Failure Graph -> MUG -> Frontier

## Invariants
- Frontier ranking is advisory; it never proves a claim.
- Model selection is routing metadata, never mathematical trust.
- Dependencies are explicit and downstream work remains blocked until prerequisites succeed.
- Queue leasing prevents duplicate execution; production PostgreSQL uses row locking and fencing.
- Only the Evidence Kernel / formal verifier may produce VERIFIED.
- Failed research is retained as routing feedback.

## Architecture
The scheduler sits above the existing V1.6 queue and V2.4 swarm. It creates a deterministic seven-role execution DAG, selects a model through Model Fabric, and enqueues only dependency-free roots. Downstream jobs become runnable only after dependency completion.

## Production hardening
Next steps are durable scheduler decision persistence, lifecycle events through the V2.7 outbox, fencing-token enforcement in the PostgreSQL queue, and worker adapters for Lean, CAS, numerical experiments, literature retrieval, and counterexample search.
