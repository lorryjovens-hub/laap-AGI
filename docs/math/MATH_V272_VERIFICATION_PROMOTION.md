# V2.7.2 — Verification Promotion Boundary

The Global Research Arena must not become an alternate truth system.

A contribution can be **scored** by the arena, but it becomes **verified** only when a canonical Evidence object is already VERIFIED.

## Promotion rule

`Contribution -> Evidence -> VERIFIED -> Arena promotion`

not:

`Contribution -> verification_ref string -> VERIFIED`

The legacy `GlobalResearchArena.verify_contribution()` method remains for compatibility. New production paths should use `ArenaVerificationService.verify_with_evidence()`.

## Lean path

`candidate proof -> Lean sandbox -> kernel success -> immutable environment/proof artifact -> Evidence(LEAN_KERNEL, VERIFIED) -> Arena promotion`

This is the boundary that allows the public research network to consume formal results without weakening the formal verification model.
