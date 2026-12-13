# MUG V2.10 — Autonomous AI Research Experiment Engine

V2.10 closes the control-plane loop between the mathematical research UI, backend API, durable database state and isolated experiment execution.

## End-to-end loop

Mathematical Universe -> Verified Insight -> Mechanism -> Algorithm Hypothesis -> Research Agent -> Experiment Planner -> Isolated Worker -> Multi-seed Benchmark -> Statistical Gate -> Evidence -> Capability Delta -> Research Memory -> RSI.

## Frontend / backend / database linkage

- Frontend polls the autonomous research status and run endpoints.
- FastAPI creates reproducible experiment plans.
- SQLite persists plans, runs, worker records and evidence digests.
- Typed research contracts connect planner, worker protocol, statistics and evidence.
- V2.10 complements the existing V2.7 RSI and V2.8/V2.9 technology pipeline.

## Research integrity

Network access and production mutation are disabled by default. A benchmark cannot become a deployment. Capability deltas are emitted only after statistical and evidence gates pass.

## Production evolution

SQLite is the control-plane baseline. It can later be replaced by PostgreSQL without changing the research API contract. Workers can move to Docker, Kubernetes or microVM isolation.
