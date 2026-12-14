# LAAP V6.6 — Scientific Learning & Recursive Discovery Core

V6.6 upgrades V6.5 from execution + accepted evidence into a bounded learning loop.

## Core loop

Question → Hypothesis → Job → Worker → Artifact → Evidence Kernel → Decision → Learning → Memory → Capability → Gap → Next Hypothesis

## Guarantees

- Accepted evidence is the only input to capability promotion.
- Generic accepted evidence without a complete measurable baseline/candidate tuple cannot create a capability claim.
- Failures and counterexamples are persistent first-class scientific memories.
- Scientific memory is content-digested and queryable from SQLite.
- Recursive discovery is bounded by depth, child count, and minimum hypothesis priority.
- The learning core only proposes research; it does not execute external actions or mutate production.
- Existing V6.5 scheduler/worker/evidence boundaries remain the execution authority.

## New persistence

- mug_scientific_memory
- mug_scientific_learning_events_v66
- mug_scientific_discovery_links

Schema migration: V229.

## ResearchStore integration

ResearchStore now exposes scientific_memory(...), scientific_learning_status(), propose_next_hypotheses(...), link_discovery_cycles(...), and recursive_discovery_status(...).

Accepted execution results are routed through ScientificLearningCore; rejected evidence is persisted as failure memory.

## Next stage

V6.7 should connect recursive discovery to DigitalResearchLife goals/reflection and add a durable parent/child cycle planner. Production workers, realtime media, and scientific-universe UI remain separately gated infrastructure.