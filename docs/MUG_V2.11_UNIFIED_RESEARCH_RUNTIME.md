# MUG V2.11 — Unified Research Runtime

## Production target

V2.11 establishes a single research control plane connecting the mathematical universe, formal verification, technology translation, algorithm experiments, evidence, capability memory and RSI.

## Runtime contract

```
Frontend
  ↓
FastAPI
  ↓
UnifiedResearchRuntime
  ├─ Mathematical / Discovery services
  ├─ Lean / Formal verification boundary
  ├─ TechnologyLab
  ├─ AutonomousResearchEngine
  ├─ Evidence + Benchmark gates
  ├─ Capability / Research Memory
  └─ RSI controller
  ↓
Durable database + append-only audit event log
```

## Full-stack linkage

The frontend reads the same backend control plane used by research services. Runtime health is available at `/api/v1/runtime/status`; persisted research runs remain available at `/api/v1/research/autonomous/runs`; audit traces are available at `/api/v1/runtime/traces/{trace_id}`.

## Auditability

Every runtime event has:
- event ID
- trace ID
- UTC timestamp
- subject and stage
- serialized payload
- parent hash
- SHA-256 event hash

This creates a verifiable append-only trace for research lifecycle events.

## Database baseline

SQLite is retained for local and single-node deployments with WAL mode, foreign-key enforcement and a 30-second busy timeout. The repository boundary isolates persistence from the research contracts so a PostgreSQL implementation can be introduced without changing the API semantics.

## Research integrity

Default invariants:
- network access disabled for research workers
- production mutation disabled
- evidence required before capability promotion
- no automatic deployment from benchmark results
- model weights, credentials and production state remain outside the research loop

## Production roadmap

V2.12 should add:
1. PostgreSQL repository implementation and migrations
2. Redis/NATS event transport for multi-worker execution
3. Docker/microVM worker pool
4. object storage for artifacts
5. OpenTelemetry traces and Prometheus metrics
6. role-based access control and signed research identities
7. formal Lean execution service
8. statistical test suite with confidence intervals and multiple-comparison correction
9. durable research-memory indexing
10. multi-agent research swarm scheduling
