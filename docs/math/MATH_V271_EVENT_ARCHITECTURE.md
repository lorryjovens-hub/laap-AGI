# V2.7.1 Event + ResearchTrace Architecture

## Goal

Make research execution observable as a durable scientific event stream without coupling the domain to Kafka, NATS, Redis or a specific database client.

## Write path

`domain operation -> DomainEvent -> outbox -> ResearchTrace -> publisher -> EventBus`

The PostgreSQL outbox schema is the production persistence contract. The in-memory implementation is a deterministic reference for tests and local development.

## Idempotency

- `event_id` is globally unique.
- `aggregate_id + sequence` is unique.
- consumers must deduplicate by event identity.
- publishing is at-least-once.
- a failed publish never marks the event published.

## ResearchTrace

The existing V1.8 hash chain remains the scientific ledger. V2.7.1 records the canonical event digest inside the trace payload, allowing later audit to prove that a trace event corresponds to the event envelope.

## Verification

A `verification.completed` event may carry evidence references, but it cannot itself create VERIFIED evidence. The verifier adapter must produce the evidence object first.

## Production adapter boundary

The next database implementation should implement:
- append with conflict-safe event_id and aggregate sequence
- claim pending events with lease semantics
- mark published / retry
- consumer checkpoints

Transport adapters should be replaceable without changing event schemas.
