# MUG V2.7 — RSI-Ready Research Loop

## Objective

Turn MUG from a mathematical research arena into an evidence-first research
operating loop that can measure and improve research trajectories without
granting agents direct authority to mutate model weights or production systems.

## Loop

Problem -> Hypothesis -> Experiment -> Verification -> Evidence ->
Improvement Proposal -> Capability Evaluation -> next Research Cycle.

Every cycle is hash chained. Verification evidence is required before an
improvement proposal can become verified.

## Trust boundaries

1. Model output is untrusted research material.
2. Lean/kernel or an equivalent verifier is the authority for formal proof.
3. Improvement proposals are data, not executable privileges.
4. Model weights, credentials, deployment, and production code remain outside
   the V2.7 loop.
5. Risk and evidence gates are deterministic and auditable.

## Next integration layers

- Connect laap_math.model_harness as the hypothesis/proof generation plane.
- Connect the V2.6 Global Research Arena as the coordination plane.
- Persist cycles through schema_v27.sql.
- Add capability snapshots and benchmark deltas.
- Add independent verifier workers and replay.
- Add a human approval gate for changes that can affect training or deployment.
- Add ResearchTrace/MUG evidence references so every claim is provenance-linked.

## Definition of RSI-ready

MUG is RSI-ready when it can run repeated, bounded, measured research cycles
where successful discoveries produce verified evidence and candidate
improvements for the next cycle, while execution authority remains explicitly
separated from the research model.
