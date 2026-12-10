# V0.4 Execution Runtime

V0.4 establishes the trusted execution boundary for mathematical research.

## Pipeline

`LLM -> structured action -> permission gate -> sandbox/tool -> evidence -> memory -> checkpoint`

### Structured actions
Actions are strict enums: SEARCH, RETRIEVE, QUERY_GRAPH, FORMULATE, CALCULATE, EXPERIMENT, FIND_COUNTEREXAMPLE, FORMALIZE_LEAN, VERIFY, REFLECT, MEMORIZE and STOP. Model output is parsed as data and is never treated as executable code.

### Tool sandbox
`DockerSandbox` executes untrusted workloads with network disabled, read-only root filesystem, ephemeral /tmp, dropped Linux capabilities, no-new-privileges, memory/CPU/PID limits and a hard timeout. There is no unsafe host fallback.

### Lean verification
`LeanWorker` now delegates to `LeanSandbox`, which runs the actual `lean` compiler/kernel inside the Docker boundary. Only a successful Lean process may return `KERNEL_VERIFIED`. The proof hash, timing and diagnostics are attached as evidence.

For Mathlib projects, `LAAP_LEAN_IMAGE` should point to a pinned image containing the exact Lean + Mathlib environment used by the project. This prevents an untracked host toolchain from becoming a source of truth.

### Durable checkpoint
`CheckpointStore` persists append-only JSONL snapshots with fsync and a SHA-256 hash chain. A corrupted or reordered checkpoint is detectable. The last snapshot reconstructs the run after process restart.

### Replay
`CheckpointReplay` validates the durable chain; `ResearchMemoryReplay` reconstructs the trajectory and isolates failures/counterexamples for future research.

## Trust invariant

A model may propose a theorem, proof or experiment. It cannot directly create mathematical truth. Truth-bearing evidence is produced only by trusted tools and formal verification.
