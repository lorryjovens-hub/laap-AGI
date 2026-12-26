# LAAP Mathematical Research OS V2.8 — Experiment Engine + Failure Graph

## Goal

V2.8 turns mathematical research from a text-generation loop into an empirical research loop:

`objective -> hypothesis -> experiment -> observation -> evidence -> failure/signal -> discovery`

The key invariant is **experiments are evidence, not proofs**. Experimental support never becomes `VERIFIED` without an explicit trusted verifier.

## Experiment Engine

Supported experiment classes:

- symbolic
- numerical
- random search
- exhaustive search
- counterexample search
- parameter sweep
- simulation
- visualization

Every `ExperimentSpec` records objective/hypothesis, operation, parameters, seed, tool/version, environment hash and timeout. Its identity is deterministic and content-addressed.

Production runners must execute through an allowlisted sandbox/tool adapter. The reference runner in V2.8 deliberately executes only registered Python callables for tests; it is not an untrusted-code execution environment.

## Failure Graph

Failures are first-class research objects:

- proof failure
- formalization failure
- counterexample
- generalization failure
- search dead end
- tool/model/resource/data failure

A deterministic failure fingerprint allows repeated dead ends to collapse into one reusable negative-knowledge signature. Edges can express relations such as `same_dead_end`, `causes`, `supersedes` or `contradicts`.

## Evidence Firewall

An experiment result can create:

- `EXPERIMENT + SUPPORT`
- `COUNTEREXAMPLE + SUPPORT`

It cannot create `VERIFIED` evidence by itself.

Lean kernel verification remains a separate trust path.

## Event Integration

V2.8 emits:

- `experiment.started`
- `experiment.completed`
- `experiment.failed`
- `research.failure_recorded`

These events can be persisted through the V2.7 outbox and later transported to NATS/Kafka without changing domain contracts.

## Persistence

`storage/experiment_v28.sql` persists specs, runs, failure records and failure edges. The schema is append-oriented and keeps raw observations/result hashes for reproducibility.

## Next stage: V2.9

V2.9 should converge the model layer into a **Model Fabric + Frontier Engine**:

1. capability-aware model registry
2. task/domain/difficulty routing
3. cost/latency/quality budgets
4. model success history
5. frontier scoring
6. experiment/failure-aware discovery ranking
7. reproducible model invocation records

That stage turns the research substrate into a self-improving research scheduler rather than a static agent swarm.
