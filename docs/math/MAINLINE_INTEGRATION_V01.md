# LAAP Mathematical Research OS — Mainline Integration V0.1

This integration line combines the Mathematical Universe Web V0.4 with the Mathematical Research OS V3.6 branch chain.

## Runtime topology

Browser → Next.js → LAAP FastAPI → Research OS → MUG / Discovery / Scheduler / Model Fabric / Experiments / Failure Graph / Proof Mining → Lean verification boundary.

## Truth model

- Mainline means merged into `main`.
- Integration branch means combined and testable, but not yet promoted.
- Implementation is not verification.
- Only the authoritative Lean kernel verification boundary can produce kernel-verified evidence.

## Local execution

```bash
docker compose -f docker-compose.math-universe.yml up --build
```

- Web: http://localhost:3000
- API: http://localhost:8000/docs
- Health: http://localhost:8000/health

The compose stack provides PostgreSQL and Redis infrastructure, but the current reference API keeps the canonical graph in memory until the persistence adapter is explicitly wired.

## Promotion gates

1. Python unit/integration tests pass.
2. Frontend TypeScript and production build pass.
3. Lean smoke theorem passes.
4. API health/readiness passes.
5. MUG/API integration tests pass.
6. No trust-boundary regression.
7. Only then promote the integration branch into main.
