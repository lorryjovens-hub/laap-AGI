# LAAP Lean Verification Environment

This directory defines the reproducible Lean verification environment used by LAAP.

## Reproducibility contract

1. Lean and Mathlib versions are pinned in `lake-manifest.json`.
2. The container image is pinned by immutable digest in `environment.lock`.
3. CI verifies the image digest before executing proofs.
4. Verification evidence records the Lean version, Mathlib revision, image digest and environment hash.
5. The host machine's Lean installation is never used by the production verifier.

The image is intentionally a build artifact. Update it through a reviewed PR and regenerate the lock metadata.

## Local verification

Set `LAAP_LEAN_IMAGE` to the pinned image from `environment.lock`, then run the repository's Lean verification tests. Production CI performs the same check inside the container.
