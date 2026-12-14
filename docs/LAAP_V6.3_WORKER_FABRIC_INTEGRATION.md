# LAAP V6.3 — Integrated Scientific Worker Fabric

V6.3 is the integration layer between the durable ResearchJobQueue and typed scientific execution.

## Contract
ResearchJobQueue → Worker Fabric → Typed Executor → Artifact → Evidence Kernel → Evidence Decision → Capability Ledger → Scientific Memory.

The fabric maps existing research actions to execution kinds:
- prove/verify → proof
- benchmark → benchmark
- research → simulation
- explore → experiment

The reference executor remains deterministic and sandboxed. Real Lean/GPU/simulation/benchmark adapters are injected into the same typed fabric.

## Invariants
- a job is claimed exactly through ResearchJobQueue
- execution is bounded and network-disabled by default
- artifacts are content-addressed
- Evidence Kernel remains authoritative
- capability promotion requires an accepted evidence decision
- external device mutation is outside the worker contract
