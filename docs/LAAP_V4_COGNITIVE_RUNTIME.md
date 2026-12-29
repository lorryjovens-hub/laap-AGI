# LAAP V4 Cognitive Runtime

LAAP V4 turns MUG scientific cognition and LAAP digital-life state into one persistent runtime.

## Runtime loop

`Perception → Attention → Self Model → World Model → Goal → Deliberation → Authority → Research Job → Worker → Evidence → Reflection → Memory → next cycle`

## Persistence guarantees

- Digital-life state is durable in SQLite.
- Self model and active goals are durable.
- Research signals are durable and replayable.
- Life events have a SHA-256 parent hash chain.
- Cognitive cycles have durable execution records.
- A restored process reconstructs perception and world-model state from durable signals.
- Trace verification is exposed as an API.

## Authority boundary

The cognitive kernel may authorize only bounded internal research intents. External side effects remain blocked until LAAP authorization and downstream worker/evidence controls are satisfied.

## Execution

A cognitive cycle can be run in observation mode or with `execute=true`. Execution only creates a research job for bounded mappings such as:

- `plan_research → research`
- `request_experiment → benchmark`
- `request_proof → prove`

The existing evidence gate remains authoritative; a pending or unverifiable worker result cannot become a successful research job.

## Restart semantics

`ResearchStore.load_digital_life()` creates a fresh organism instance and hydrates its durable state, goals, signals, events, and world model. This is the first step toward full event-sourced deterministic replay.

## Next layer

The next production stage is a true event-sourced LAAP runtime with deterministic replay, durable memory reconstruction, capability updates from accepted evidence, scheduled research cycles, and a unified LAAP protocol adapter.
