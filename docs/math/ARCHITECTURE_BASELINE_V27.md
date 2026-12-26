# LAAP Mathematical Research OS — Architecture Baseline V2.7

## Purpose

V2.7 is an architecture-convergence release. It does not add another isolated feature layer. It establishes the canonical contracts that connect the existing Mathematical Universe Graph (MUG), formal mathematics, research execution, discovery, model harness, swarm, and global research arena.

## Eight kernels

1. **Universe Kernel** — canonical mathematical objects and identities.
2. **MUG Kernel** — typed mathematical graph and deterministic revisions.
3. **Formal Mathematics Kernel** — Lean/Mathlib declarations, proof artifacts, environments and kernel evidence.
4. **Research Kernel** — objectives, runs, decisions, cycles, traces and failures.
5. **Discovery Kernel** — frontier candidates, gaps, signals and ranking.
6. **Agent Kernel** — roles, permissions, proposals, task execution and bounded autonomy.
7. **Evidence Kernel** — provenance, trust, verification and evidence bundles.
8. **Research Network Kernel** — participants, problems, contributions, reputation and collaboration.

## Canonical domains

- Canonical Mathematics
- Formal Mathematics
- Research
- Agent
- Arena

Derived indexes (vectors, search indexes, visualization tiles and caches) are never sources of truth.

## Canonical identity

Every durable object MUST have a deterministic content-addressed identity:

`laap:<domain>:<kind>:v<identity-version>:sha256:<digest>`

Identity inputs must be canonicalized before hashing. Runtime timestamps, transport metadata and mutable counters are excluded from identity unless explicitly part of the object semantics.

## Trust model

- MODEL_OUTPUT: proposal/context only.
- SOURCE: externally attributed evidence.
- EXPERIMENT: computational evidence; reproducibility required.
- COUNTEREXAMPLE: disproof evidence when independently reproducible.
- HUMAN_REVIEW: review evidence, not kernel verification.
- LEAN_KERNEL: authoritative formal verification evidence.

No API, agent, RAG result or arena contribution may self-promote an object to VERIFIED.

## ResearchTrace

ResearchTrace is the scientific ledger. Every meaningful research transition should record actor, inputs, outputs, tools, model, evidence, decision and failure metadata. The existing hash-chain implementation remains the compatibility layer; V2.7 adds canonical event envelopes and an outbox boundary.

## Event architecture

`service -> domain event -> outbox -> event bus -> consumers`

The outbox is the durability boundary. Event delivery is at-least-once; consumers must be idempotent. NATS/Kafka/Redis are transport adapters, not domain dependencies.

## Migration rule

Existing V0.4–V2.6 modules remain usable. V2.7 introduces adapters instead of rewriting working subsystems in place. New code should depend on canonical contracts and translate legacy objects at boundaries.

## Verification firewall

The only path to formal VERIFIED status is trusted verification evidence. In particular, Lean kernel success plus an immutable environment/proof artifact can create LEAN_KERNEL evidence. Model confidence, retrieval score, leaderboard score and human assertions cannot substitute for kernel evidence.

## Initial implementation scope

- canonical identity package
- canonical evidence package
- domain event + outbox package
- research kernel compatibility models
- cross-kernel adapters
- architecture conformance tests

## Non-goals

- replacing PostgreSQL
- forcing a specific vector database
- forcing a specific event bus
- coupling the core to a particular model provider
- allowing frontend writes to canonical state
