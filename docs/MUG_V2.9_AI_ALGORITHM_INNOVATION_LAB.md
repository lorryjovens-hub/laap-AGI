# MUG V2.9 — AI Algorithm Innovation Lab

V2.9 turns the V2.8 translation layer into a controlled experiment system.

## Execution pipeline

1. Mathematical insight is verified.
2. Mechanism Miner extracts engineering levers.
3. Algorithm Synthesizer creates a falsifiable hypothesis.
4. BenchmarkSpec freezes baseline, candidate, metric, seeds and budget.
5. BenchmarkRunner executes both paths against identical seeds.
6. Evidence is attached to the result.
7. Capability Delta is calculated.
8. CapabilityMemory records the resulting capability snapshot.
9. The V2.7 RSI loop can consume the snapshot as evidence for a future cycle.

## Isolation

The sandbox has explicit policy boundaries:
- network disabled by default
- production mutation disabled
- runtime budget
- memory budget contract
- executor injection for container/Kubernetes workers

The current runner is intentionally lightweight. A production worker should run each experiment in an isolated container or microVM and persist artifacts to immutable object storage.

## Research integrity

No benchmark result without evidence. No deployment from a benchmark alone. Prototype/deployment promotion remains a separate gated operation.
