# LAAP Mathematical Research OS V0.8 — Formal Mathematical RAG

V0.8 adds a declaration-level retrieval substrate on top of the V0.7 formal theorem graph.

Pipeline:
Lean source -> declaration record -> theorem graph -> hybrid retrieval -> theorem neighborhood -> RAG context -> model -> action -> Lean verification.

The scanner is deliberately conservative: it indexes common Lean declaration headers but does not claim semantic parsing or proof correctness.

Each declaration is identified with source ID, immutable source revision, file/line range, declaration name/kind, content hash, and a deterministic identity.

Hybrid retrieval combines deterministic lexical retrieval with an optional vector provider. Vector similarity is a derived signal only and can never change formal verification status.

RAG context contains primary theorem candidates plus graph-neighborhood declarations. This is theorem-aware retrieval rather than ordinary document RAG.

Trust boundary:
candidate -> proof artifact -> pinned Lean environment -> Lean kernel -> evidence.

Next V0.9:
- manifest/cursor-driven corpus ingestion
- dependency extraction from Lean environments
- proof-state-aware retrieval
- embedding index with model/version hashes
- reranking
- retrieval evaluation datasets
- SEARCH_FORMAL research-agent tool.
