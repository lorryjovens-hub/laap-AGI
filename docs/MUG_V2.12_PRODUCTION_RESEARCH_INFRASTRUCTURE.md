# MUG V2.12 — Production Research Infrastructure

V2.12 moves the MUG research stack from a unified runtime into a production-oriented control plane.

## Architecture

```
Frontend
   │
FastAPI control plane
   │
ResearchStore
   ├── Repository boundary
   ├── Explicit migrations
   ├── Job queue / leases / idempotency
   ├── Content-addressed artifacts
   ├── Runtime event log
   ├── Capability authorization
   └── Metrics
        │
Research / Technology / Experiment / Evidence / RSI
```

## Production primitives

### 1. Persistence boundary

`SQLiteResearchRepository` owns the current local control-plane database.

Schema upgrades are explicit and monotonic:

- V2.10 research control plane
- V2.11 unified runtime
- V2.12 production infrastructure

The repository boundary is deliberately separated from research-domain services so a PostgreSQL implementation can replace SQLite without changing the research API.

### 2. Research jobs

`ResearchJobQueue` provides:

- idempotency keys
- transactional enqueue
- worker leases
- retry attempts
- dead-letter state
- durable payload/result/error state

This is the control-plane contract for future Redis/NATS/Kafka-backed distributed workers.

### 3. Artifact integrity

`ContentAddressedArtifactStore` hashes every artifact with SHA-256 and stores provenance metadata.

The same abstraction can later target S3-compatible object storage without changing evidence semantics.

### 4. Runtime provenance

The V2.11 append-only event log is extended with parent hashes.

A trace can now be verified independently through:

`GET /api/v1/runtime/traces/{trace_id}/verify`

The verification result identifies invalid events instead of silently trusting stored state.

### 5. Capability security

Research identities have explicit roles:

- viewer
- researcher
- verifier
- operator
- admin

Actions are capability-gated. Production mutation remains disabled by default.

### 6. Observability

The runtime now exposes a dependency-free metrics core through:

`GET /api/v1/metrics`

OpenTelemetry and Prometheus adapters can consume the same metric snapshot later without coupling the research engine to a vendor.

## API surface

- `GET /health`
- `GET /ready`
- `GET /api/v1/metrics`
- `GET /api/v1/runtime/status`
- `GET /api/v1/runtime/traces/{trace_id}`
- `GET /api/v1/runtime/traces/{trace_id}/verify`
- `POST /api/v1/runtime/events`
- `GET /api/v1/research/jobs`
- `POST /api/v1/research/jobs`
- `POST /api/v1/research/jobs/{job_id}/claim`

## Safety boundary

The research runtime remains intentionally conservative:

- network disabled by default
- production mutation disabled
- evidence required before capability claims
- experiments execute through an isolated worker contract
- artifacts are content-addressed
- runtime history is append-only and hash-linked
- research jobs are durable and idempotent

V2.12 does **not** claim that local SQLite plus in-process workers is already a globally distributed production cluster. It establishes the interfaces and invariants required to build that layer safely.

## Next engineering frontier

1. PostgreSQL repository implementation + migration parity
2. Redis/NATS distributed queue adapter
3. Docker/microVM worker executor
4. S3-compatible artifact repository
5. OpenTelemetry + Prometheus exporters
6. signed evidence using a real cryptographic identity provider
7. Lean execution service with resource quotas
8. statistical correction / multiple-testing control
9. research-memory indexing and provenance-aware retrieval
10. multi-agent research swarm with admission control
