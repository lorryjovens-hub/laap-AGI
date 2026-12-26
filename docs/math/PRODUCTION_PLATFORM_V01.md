# LAAP Mathematical Research OS — Production Platform v0.1

This release establishes the application boundary for a production-oriented research platform.

## Layers

- Core: canonical mathematical entities, graph, provenance and formal declarations.
- API: versioned application service for search and entity access.
- Model Gateway: provider-neutral research-model routing.
- Research Agent Runtime: stable run/step contracts.
- Web: separate frontend consuming the API; never writes directly to the database.
- Operations: health, tracing, metrics, audit events, durable jobs and dead-letter queues.

## Non-negotiable rules

1. Model outputs are research proposals, never verified mathematical truth.
2. Every research run records a stable run ID and model/provider metadata.
3. Tool execution is sandboxed and permissioned.
4. Canonical mathematical objects are the source of truth; indexes are derived artifacts.
5. External records retain provenance and license metadata.
6. Only actual Lean kernel execution can produce KERNEL_VERIFIED status.

## Next wave

FastAPI/OpenAPI, React or Next.js research workspace, PostgreSQL repository and migrations, durable research-run events, model adapters, worker orchestration, Lean sandbox, OpenTelemetry, authentication/RBAC, multi-tenancy, public-source connectors and entity resolution.
