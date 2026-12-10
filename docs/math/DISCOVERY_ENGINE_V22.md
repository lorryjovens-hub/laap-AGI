# MUG V2.2 — Mathematical Discovery Engine

V2.2 adds a provenance-first discovery frontier above MUG, the formal theorem graph,
formal RAG, and the multi-agent research runtime.

Pipeline:

MUG/Formal Graph/RAG -> Knowledge Gaps -> Signals -> Candidate Generator -> Dedup/Score -> Frontier -> Triage -> Counterexample/Proof/Formalization -> Lean -> MUG

Discovery strategies:
- unproved claims
- contradictions
- generalizations
- analogies
- missing links

Trust boundary:
A DiscoveryCandidate is a hypothesis, never mathematical truth. Novelty is only
heuristic relative to the supplied corpus revision. The engine never mutates MUG
and never promotes a candidate to verified.

Failure memory:
failure_penalty is an explicit score component so repeated dead ends can be
down-ranked. Durable signals and decisions make later learning possible.

Next: V2.3 benchmark/evaluation harness, then V2.4 research swarm.
