# LAAP Mathematical Universe Graph — V0.4

## Mission

MUG v0.4 is the mathematical research substrate inside LAAP. It is not a
paper search engine. It provides canonical mathematical entities, typed
relations, research episodes, counterexample memory, and a replaceable
storage boundary for future formal verification and multi-agent discovery.

## Invariants

1. Formal-first: claims need a path to machine-checkable semantics.
2. Provenance-first: imported and generated objects carry source IDs.
3. Failure is data: disproved conjectures and failed proof attempts are retained.
4. Reproducibility: experiments belong to research episodes.
5. Storage independence: the v0.4 graph is an in-memory reference adapter.
6. Verification firewall: LLM output alone never creates VERIFIED mathematics.

## Components

- laap_math.models: canonical entities and research episodes
- laap_math.ontology: relation vocabulary and type constraints
- laap_math.graph: reference Mathematical Universe Graph
- laap_math.discovery: hypothesis and counterexample primitives
- laap_math.research: research-episode memory

## Target data plane

Papers and metadata -> Definitions/Theorems -> Formal statements -> Proofs ->
Experiments -> Counterexamples -> Research episodes -> New conjectures.

## Next wave

PostgreSQL/pgvector, graph-store adapter, Lean/Mathlib verification service,
arXiv/OpenAlex/OEIS/LMFDB ingestion, GraphRAG, proof benchmarks, and the
multi-agent Research Lab.
