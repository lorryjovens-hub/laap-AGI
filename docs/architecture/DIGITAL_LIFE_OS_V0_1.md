# LAAP Digital Life OS v0.1

## Purpose
This release establishes the first executable vertical slice: Life Process, Body Registry, Policy, World State, Memory Fabric and Event Trace.

## Stack
Hardware -> EwokOS -> KUDA/Compute ABI -> Body OS -> LNP/Neural Fabric -> Cognitive OS -> NEXUS -> World/Memory/Agency -> Ecosystem.

The Python reference runtime intentionally stays above the kernel boundary. EwokOS/KUDA integration will be an adapter, not a hard dependency.

## Contracts
- LifeProcess: persistent identity and lifecycle abstraction.
- BodyManifest: device capabilities and embodiment contract.
- PolicyEngine: default-deny action authorization.
- WorldStore: authoritative semantic state separated from model beliefs.
- MemoryFabric: persistent-memory interface.
- Event: append-oriented trace record.
- CognitiveRuntime: orchestrates the contracts.

## Next
1. LNP v0 schemas and codec.
2. PC Brain and Android Body reference clients.
3. NATS/JetStream event adapter.
4. PostgreSQL event store.
5. Capability Graph and signed action envelope.
6. Offline replay/sync.
7. EwokOS/KUDA adapter.
