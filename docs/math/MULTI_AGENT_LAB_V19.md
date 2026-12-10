# MUG V1.9 — Multi-Agent Mathematical Research Lab

V1.9 adds a bounded multi-agent research orchestration layer.

## Agent roles

- Explorer — map definitions, concepts and nearby results
- Literature — retrieve source-backed research context
- Counterexample — attack conjectures and boundary cases
- Proof — search proof strategies
- Formalizer — produce formal proof targets
- Critic — challenge evidence and assumptions
- Synthesizer — integrate findings without promoting unverified claims

## Execution model

`Research Objective -> Planner -> DAG -> Queue/Worker -> Agent Adapter -> Finding -> Evidence/Trace -> MUG`

The planner produces a bounded DAG. Dependencies prevent downstream tasks from running before prerequisites complete.

## Trust boundary

Agent findings are proposals. They do not become mathematical truth automatically. Evidence must pass through the V1.8 evidence boundary; formal claims require trusted verification.

## Production direction

The current lab is an orchestration contract with a deterministic in-memory reference implementation. V2 should connect it to the durable research queue, worker leases, model gateway, Lean sandbox, graph/RAG services and persistent task state.
