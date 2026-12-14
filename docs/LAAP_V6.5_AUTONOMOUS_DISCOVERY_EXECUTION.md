# LAAP V6.5 — Autonomous Discovery Execution

V6.5 closes the next missing runtime boundary: a Research Job produced by the scientific swarm can now be dispatched by a durable scheduler through the same ResearchStore execution path.

## Loop

Question -> Hypothesis -> Swarm -> ResearchJobQueue -> Autonomous Scheduler -> Worker Fabric -> Artifact -> Evidence Kernel -> Accepted Decision -> Scientific Memory / Capability Ledger -> next hypothesis.

## Learning invariant

Accepted evidence becomes a learning event only after the Evidence Kernel accepts it. The system never learns from rejected evidence as if it were fact; rejected evidence can remain a first-class failure/counterexample record.

## Execution invariant

The scheduler does not call workers directly. It calls ResearchStore.execute_scientific_job, preserving job leases, artifact storage, trace binding, Evidence Kernel verification, and capability promotion boundaries.

## Production invariant

Real scientific executors are explicit adapters. The deterministic executor remains reference-only.
