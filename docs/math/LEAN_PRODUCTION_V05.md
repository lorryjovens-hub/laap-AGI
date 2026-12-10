# V0.5 — Production Lean Formal Mathematics Infrastructure

V0.5 converts Lean verification from a floating CLI invocation into a reproducible, auditable formal-verification environment.

## Pinned baseline

The repository tracks stable Lean **4.36.0** and Mathlib revision **fc4f59e577feb1a4956671bc04ac18aaaf8cd842**. Lean 4.37.0 is still a release candidate, so production remains on 4.36.0.

## Production contract

```
Proof artifact
   ↓
Pinned Lean + Mathlib project
   ↓
Immutable container image
   ↓
Network-disabled execution sandbox
   ↓
Lean compiler
   ↓
Lean kernel
   ↓
Verification Evidence
```

Every production verification is attributable to the exact Lean version, Mathlib commit, immutable image digest, lake-manifest SHA-256, environment hash, proof SHA-256, compiler/kernel output and resource/time metadata.

## Image promotion

The repository intentionally does **not** invent a Docker digest. The bootstrap `environment.lock` is completed by `scripts/materialize_lock.py` against the actual registry digest of the built image.

Production deployment:
1. build the pinned Lean + Mathlib image;
2. push it to an approved registry;
3. run `materialize_lock.py`;
4. review the generated lock;
5. deploy with `LAAP_LEAN_IMAGE=image@sha256:<digest>`;
6. refuse verification if the digest or lock metadata does not match.

## Formal smoke test

`LaapFormal.lean` is a minimal kernel-checked theorem. The container build executes it with `lake env lean` before image promotion.

The stable/release status and Mathlib v4.36.0 revision are tracked from the upstream Lean and Mathlib release metadata.