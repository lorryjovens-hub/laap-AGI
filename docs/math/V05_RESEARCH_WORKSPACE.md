# LAAP Mathematical Research OS V0.5

V0.5 turns the research substrate into an observable research workspace.

## Product surfaces
- Universe: canonical mathematical entities and relations.
- Frontier: open problems and research gaps.
- Research: active runs, hypotheses, evidence and failures.
- Proof: Lean artifacts and verification state.
- Memory: durable research trajectories and replayable decisions.

## System boundary
Browser -> Research API -> Mathematical Universe / Research Memory / Agent Runtime -> Tools -> Verification -> Evidence.

The browser is a presentation layer only. It never writes canonical mathematical objects directly.

## Dashboard contract
GET /api/v1/dashboard returns aggregate counts suitable for the workspace overview. Search remains GET /api/v1/search and entity detail remains GET /api/v1/entities/{id}.

## V0.5 principle
Visualization is not decoration: every visual node, status and trajectory should map to a canonical object, event or evidence record. The UI is therefore an observability surface over the research system.
