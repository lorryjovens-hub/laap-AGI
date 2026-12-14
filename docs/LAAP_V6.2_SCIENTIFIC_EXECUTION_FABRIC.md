# LAAP V6.2 — Scientific Execution Fabric

The execution fabric converts scientific swarm tasks into bounded, auditable execution requests.

## Pipeline
Research Task → Scheduler/Lease → Typed Worker → Sandbox → Artifact → Evidence Kernel → Capability Ledger → Memory.

## Worker kinds
Proof, Simulation, Benchmark, Experiment.

## Safety
Network is disabled by default. Production mutation is not part of the execution contract. Workers must be explicitly registered. Artifacts are content-addressed and evidence promotion remains a separate gate.

## Production adapters
The deterministic executor is only a contract-level reference implementation. Production adapters must connect the existing ResearchJobQueue, LeanSandbox, benchmark runner, GPU/simulation workers and object storage without weakening evidence gates.
