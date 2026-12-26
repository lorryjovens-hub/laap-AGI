# MUG V2.12.1 — Distributed Worker Boundary

The next production boundary is deliberately an adapter, not a hard dependency.

Research jobs are separated from execution infrastructure:

`ResearchJobQueue → WorkerExecutor → isolated runtime → ArtifactStore`

## Worker contract

A worker advertises:

- CPU/GPU/TPU class
- CPU cores
- memory
- GPU count
- network capability

The default capability is network-disabled.

## Execution policy

Every worker must satisfy:

- network disabled unless explicitly isolated
- production mutation disabled
- finite runtime budget
- finite memory budget
- finite output budget
- deterministic job identity

## Deployment adapters

The same `WorkerExecutor` contract can be implemented by:

1. local process
2. Docker container
3. Kubernetes Job
4. Firecracker microVM
5. GPU cluster scheduler

The control plane must not depend on any single execution backend.

## Architectural invariant

`Research Control Plane != Execution Plane`

This separation is critical for a global mathematical research system: database failures must not become arbitrary code execution, and worker failures must not corrupt research provenance.
