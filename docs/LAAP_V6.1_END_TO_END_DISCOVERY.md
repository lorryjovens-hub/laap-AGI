# LAAP V6.1 — End-to-End Scientific Discovery

V6.1 turns the V6 scientific cycle into an integration boundary for the existing LAAP runtime.

## Closed loop
Realtime Media → Observation → Question → Swarm → Research Dispatch → Worker → Evidence → Memory → Capability → Multimodal Output → World.

## Integration contract
- observations are typed and timestamped
- research tasks are explicit dispatch units
- execution remains behind the existing ResearchJobQueue and worker policy
- evidence must be accepted before synthesis/capability promotion
- memory records research questions and evidence provenance
- no external device action is implicitly authorized

## Production hardening
The next production pass must replace the lightweight bridge with direct persistence adapters, transactional dispatch, deterministic replay, PostgreSQL/object storage adapters, and end-to-end CI.