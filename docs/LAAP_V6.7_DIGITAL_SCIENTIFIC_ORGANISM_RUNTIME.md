# LAAP V6.7 — Digital Scientific Organism Runtime

V6.7 connects the persistent DigitalResearchLife runtime to the MUG scientific discovery pipeline.

## Integrated loop

Perception → Life State → Goal Hierarchy → Reflection → Scientific Question → Hypothesis → Discovery Cycle → Research Jobs → Evidence/Failure → Scientific Memory → Reflection → Next Goal

## Implemented

- Persisted life goals created through ResearchStore.
- Explicit life-triggered discovery-cycle API; no uncontrolled background recursion.
- Observation context is assembled from the organism's recent sensory buffer and active goal.
- Reflection questions and goal gaps seed MUG discovery planning.
- Each life cycle records goal, parent cycle, depth, question, and status.
- Parent/child life cycles are also linked into the V6.6 scientific discovery lineage.
- Cycle completion/failure status is synchronized back to the life-cycle record.
- Life events are written through the existing hash-linked life runtime event path.
- Reflection snapshots are persisted per discovery cycle.
- Explicit maximum depth prevents unbounded recursive research.

## API

- POST /api/v1/life/{life_id}/goals
- POST /api/v1/life/{life_id}/research-cycles
- GET /api/v1/life/{life_id}/research-cycles

Starting a research cycle requires an active goal. A child cycle requires a valid parent cycle and must remain below the caller-specified depth budget.

## Persistence

Migration V230 adds:

- mug_life_discovery_cycles
- mug_life_reflection_records

## Safety boundary

V6.7 creates research plans and queued jobs. It does not autonomously execute external actions, access devices, or mutate production. Execution remains behind the V6.5 scheduler/worker/evidence boundaries.

## Validation status

Focused integration tests are included. CI must run on the PR branch before this stage is considered validated.

## Next

V6.8 should close the learning/reflection loop: consume accepted evidence and counterexamples into life beliefs and goal progress, then propose a bounded next goal based on verified capability deltas and unresolved gaps.