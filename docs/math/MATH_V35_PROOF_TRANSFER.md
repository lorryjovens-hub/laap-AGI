# V3.5 Mathlib Declaration Graph + Proof Transfer

V3.5 turns mined Lean artifacts into a revision-pinned declaration graph and a
proposal-only proof-transfer engine.

## Guarantees
- declaration identity is content-addressed and deterministic;
- source revision is mandatory;
- dependencies are explicit graph edges;
- transfer candidates are discovery context, never proof;
- only the Lean verification bridge can create LEAN_KERNEL / VERIFIED evidence;
- failed or unverified transfer attempts remain eligible for downstream research memory.

## Pipeline
Mathlib/Lean source -> Lean parser -> Mathlib declaration graph -> proof pattern ->
transfer candidate -> discovery signal/knowledge gap -> Frontier -> Research Scheduler ->
Lean formalization -> Verification Firewall -> Evidence Kernel -> Research Feedback.

## Production hardening
The regex parser remains a compatibility parser. A production deployment should
replace it with a Lean AST/export pipeline and resolve namespaces/overloads against
the pinned Mathlib environment before persisting declarations.
