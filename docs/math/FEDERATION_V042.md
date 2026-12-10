# LAAP Mathematical Universe V0.4.2

V0.4.2 establishes the federation boundary for public mathematics research and
machine-checked mathematics.

Data planes:
1. Research: papers, authors, topics, citations and research streams.
2. Object: structured mathematical objects and computed invariants.
3. Problem: conjectures, open problems, counterexamples and claims.
4. Formal: Lean declarations, mathlib modules, proofs and dependencies.
5. Evidence: provenance, licenses, hashes, retrieval timestamps and parser versions.

Initial source families: OpenAlex, arXiv, OEIS, LMFDB, Mathlib, Formal Conjectures,
OpenAI formal mathematics and Anthropic formal mathematics.

Truth model: research status and verification status are independent. A claim is
not kernel-verified merely because a paper or language model asserts it.

Lifecycle:
source -> raw artifact -> hash/dedup -> parse -> normalize -> entity resolution
-> provenance -> canonical entity -> graph -> retrieval/index.

Formal lifecycle:
informal claim -> formal declaration -> proof search -> Lean elaboration/check
-> kernel verification -> dependency graph.

This release provides contracts and schemas, not a claim of a complete world crawl.
