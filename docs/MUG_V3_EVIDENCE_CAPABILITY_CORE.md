# MUG V3 Evidence & Capability Core

MUG V3 establishes a strict scientific boundary between **research output** and **claimed capability**.

## Invariant

`Experiment → Evidence → Verification → Accepted Decision → Capability Ledger`

A benchmark result, theorem proof, or research-agent output cannot update capability memory merely because a worker completed.

## Evidence Kernel

The kernel verifies:
- durable artifact existence and SHA-256 integrity;
- runtime trace hash-chain integrity;
- finite benchmark observations;
- explicit evidence identity.

Formal Lean verification remains a stronger domain-specific gate: Lean evidence must still reach `kernel_verified`.

## Capability Ledger

The capability ledger is append-only and requires a persisted `accept` evidence decision. Every capability claim retains:
- evidence ID and digest;
- verification decision;
- trace ID;
- baseline/candidate scores;
- metric and capability name;
- provenance timestamp.

This makes capability claims auditable and prevents rejected or unverifiable experiments from silently improving the system's reported intelligence.

## Global architecture

`Mathematical Knowledge Graph → Research Runtime → Evidence Kernel → Capability Ledger → Research Memory → Hypothesis Engine`

V3 is intentionally conservative: it increases epistemic reliability before increasing autonomous research power.
