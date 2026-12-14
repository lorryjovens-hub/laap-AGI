# LAAP V6.10 — Canonical Contract Fabric

## Objective

V6.10 establishes one transport-neutral, versioned event contract boundary for
NEXUS, Realtime Media Fabric, the persistent world model, MUG/scientific
runtime, memory adapters and future body transports. It is a contract layer,
not a new runtime or message broker.

## Implemented in this phase

- `EventEnvelope`: event identity/type, exact schema version, event and emit
  timestamps, producer, correlation/trace IDs, subject, idempotency key,
  privacy class, semantic payload and provenance.
- Canonical JSON encoding and SHA-256 content digest.
- Strict envelope field validation, finite timestamps, bounded payload and
  provenance sizes, and explicit privacy-class values.
- `ContractRegistry`: exact-version contract registration and validation.
- Explicit payload upcaster graph. Version changes are never silently accepted
  or guessed; a migration path must be registered and tested.
- V6.7 `ObservationEvent` adapter to the canonical `laap.observation.accepted`
  event without transferring raw media bytes.
- JSON Schema 2020-12 documents for the envelope and observation payload.

## Architectural invariants

1. Schema version and package version remain separate versioning systems.
2. Event type is stable semantic identity; schema version describes its payload
   contract.
3. Unknown envelope fields and unregistered schema versions fail closed.
4. Upcasters are explicit, deterministic migration functions.
5. Raw media remains in the media plane; envelopes contain semantic facts and
   opaque artifact references.
6. Provenance is carried across service boundaries.
7. A valid event is not an authorized action. Policy and Agency Kernel remain
   separate gates.

## Current boundary

This is an in-process registry and JSON Schema contract package. It does not
claim a distributed schema registry, Kafka/NATS deployment, multi-region event
bus, authenticated LNP transport, encryption/key management or production
multi-tenant isolation. Those require dedicated infrastructure and security
validation.

## Verification

Run the focused contract suite:

```bash
python -m pytest tests/test_v610_contract_fabric.py -q
```

The full repository CI currently exposes unrelated pre-existing failures in
older MUG/database, frontend and Lean pin checks. Those failures must be
triaged independently; V6.10 must not mask or skip them.
