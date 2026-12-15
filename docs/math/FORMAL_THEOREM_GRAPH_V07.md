# LAAP Mathematical Research OS — V0.7 Formal Theorem Graph

V0.7 makes formal mathematics queryable as a theorem/dependency graph.

## Architecture

`formal source -> declaration -> theorem node -> dependency edges -> proof artifact -> Lean environment -> kernel evidence`

The canonical graph stores declaration identity and dependencies. Search indexes are derived state and can be rebuilt.

### Search

The initial retrieval is deterministic lexical search over theorem names, statements and tags. Embeddings are explicitly non-authoritative and can be added in V0.8.

### Proof cache

Evidence is keyed by `declaration_id + environment_hash + proof_hash`. A proof checked in one Lean/Mathlib environment cannot silently become evidence for another.

## Next

V0.8 should add declaration-level corpus ingestion, hybrid lexical/vector retrieval, theorem-neighborhood retrieval, proof-state context construction and multi-stage proof search orchestration.
