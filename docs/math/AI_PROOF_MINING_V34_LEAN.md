# V3.4 Lean Proof Mining

V3.4 adds deterministic source-level Lean declaration and dependency extraction.

It extracts imports, theorem/lemma/example/def/abbrev/opaque declarations, tactic-like proof steps, and declaration-to-declaration references.

The parser is not a Lean kernel. kernel_verified remains false until the authoritative Lean verification boundary produces verified kernel evidence.

Next hardening:
- replace regex parsing with Lean AST export
- resolve namespaces and overloaded identifiers
- connect Mathlib declaration IDs and source revisions
- execute extracted proof artifacts in the production Lean sandbox
- persist environment hash and verifier identity
