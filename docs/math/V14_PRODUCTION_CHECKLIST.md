# V1.4 production checklist

## Completed

- [x] bounded graph neighborhood API
- [x] deterministic graph query ordering
- [x] research context orchestration
- [x] provenance-aware source records
- [x] formal retrieval hook
- [x] read-only API surface
- [x] health/readiness endpoints
- [x] graph query indexes
- [x] focused unit/API contract tests

## Deliberate non-goals

V1.4 does not yet claim:
- distributed graph execution;
- universal source-specific identity resolution;
- production vector database integration;
- asynchronous long-running research jobs;
- automatic theorem proving;
- authentication/authorization;
- truth promotion based on retrieval.

## Remaining production hardening

V1.5 should add:
1. authenticated research sessions and RBAC;
2. asynchronous job queue and durable research runs;
3. evidence bundles/citation export;
4. OpenTelemetry traces and metrics for graph/RAG latency;
5. vector index provider with explicit model/version metadata;
6. graph visualization query tiles;
7. evaluation datasets and regression gates.
