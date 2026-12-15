# LAAP Digital Life OS V0.2

V0.2 is the first **One Brain / Two Bodies** control-plane slice.

## Core services

- identityd: identity root and delegated capability issuance
- capabilityd: capability catalog and provider routing
- actiond: Action IR lifecycle and execution verification
- fabricd: semantic event transport; current reference is in-memory
- worldd: event-sourced global semantic state
- memoryd: five-tier memory fabric and consolidation
- body registry: body manifests and capability discovery

## Security invariant

A body never receives the identity-root secret. The reference authority issues short-lived, body-scoped delegation tokens. Production must move signing into an HSM/KMS or device-attested asymmetric identity service.

## State model

    Observation
       |
       v
    World Event Log
       |
       +--> Global World State
       |
       +--> Belief Store
       |
       +--> Memory Commit
       |
       v
    NEXUS Planning
       |
       v
    Action IR
       |
       v
    Policy + Delegation
       |
       v
    Capability Router
       |
       v
    Body

World observations are not automatically treated as beliefs. Provenance and replayability remain first-class.

## Production substitution map

| Reference | Production |
|---|---|
| InMemoryNeuralFabric | NATS/JetStream or Kafka/Redpanda |
| WorldStore event list | durable event log + projections |
| MemoryFabric dict | PostgreSQL/object store/vector/graph adapters |
| HMAC authority | KMS/HSM + asymmetric device identity |
| BodyRegistry | persistent registry + health/attestation |
| ActionEngine | action scheduler + policy engine + execution adapters |
| KudaAdapter | real KUDA compute ABI adapter |
| EwokOSAdapter | real EwokOS process/IPC/capability adapter |

## Exit criteria

1. PC brain and Android body can register independently.
2. Capability routing selects a body without hard-coded device logic.
3. Delegated action authorization is body-scoped and expiring.
4. Offline body queues semantic events and replays them after reconnect.
5. World state can be rebuilt from the event log.
6. High-risk actions remain default-deny and auditable.
