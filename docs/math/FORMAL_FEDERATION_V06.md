# LAAP Mathematical Research OS — V0.6 Formal Mathematics Federation

V0.6 turns Lean verification into a reusable formal-evidence layer rather than a one-off checker.

## Components

- **Formal Source Registry** — immutable source/revision identity for Mathlib, Formal Conjectures, benchmarks, and external Lean projects.
- **Proof Artifact Registry** — content-addressed evidence keyed by declaration, source revision, proof hash, and environment hash.
- **Axiom Audit** — explicit `#print axioms` boundary; unknown output is never treated as axiom-free.
- **Lean toolchain pin** — `formal/lean/lean-toolchain` records the exact Lean toolchain family.
- **Formal dependency graph** — existing `ProofDependencyGraph` remains the canonical declaration-level graph.

## Trust model

A theorem is not considered formally verified merely because a source repository contains it. LAAP records:

`source -> declaration -> proof artifact -> environment -> kernel result -> axioms/dependencies`.

A proof artifact checked under environment A cannot be silently reused under environment B.

## Federation contract

Each imported formal source must provide:

1. stable source identifier;
2. immutable revision or content digest;
3. license/provenance metadata;
4. module/declaration mapping;
5. ingestion timestamp and source cursor at the pipeline layer.

Initial source families:

- Mathlib
- Formal Conjectures
- miniF2F
- ProofNet
- Lean Workbook
- public Lean research projects

V0.6 intentionally implements the registry/evidence contracts first. Network crawling and large-scale import remain separate ingestion jobs.

## Next step

V0.7 should build the theorem/proof graph index, formal search, semantic retrieval, proof-cache service, and multi-stage proof search orchestration.
