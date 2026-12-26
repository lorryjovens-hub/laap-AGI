# LAAP Mathematical Research OS V2.0 — AI Mathematician Core

V2.0 upgrades the V1.9 multi-agent DAG into a bounded research control loop.

## Control plane
Research objective -> deterministic run -> bounded cycle -> planner -> multi-agent lab -> findings -> next-cycle decision.

## Trust boundary
Agent findings are proposals. RAG, graph retrieval and model confidence are contextual evidence only. A theorem becomes mathematically verified only through the existing formal verification boundary and Lean kernel evidence.

## Production invariants
- deterministic run/cycle/decision identifiers;
- bounded cycles and execution steps;
- failures are retained and can block downstream work;
- no direct agent mutation of canonical MUG state;
- durable SQL state records the control plane;
- next adapter layer connects ResearchQueue, ModelGateway, LeanSandbox, EvidenceBundle and ResearchTrace.
