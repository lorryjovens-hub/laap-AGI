# MUG Tensor Geometry Laboratory v0.1

## Scope and trust

This independent Python module is a reproducible experimental substrate, not a
reimplementation or validation of any recent preprint's full theory. The planar
shared-index functional is a chosen normalized experiment. Rational product
formula and flattening rank bounds are classical mathematics. No result proves
the matrix multiplication exponent, RH, Schanuel, or VP/VNP.

Research trust classes:
- numerical_experiment: finite precision geometric evaluation.
- exact_instance_check: exact rational computation for specific inputs.
- formally_verified: reserved for the existing MUG Evidence Kernel after an
  independent proof checker accepts a precisely specified proposition. This
  module does not emit this class.

## Run locally

Python 3.11+; no extra runtime dependencies for the module itself.
From the repository root:

```sh
python -m laap.tensor_geometry planar_price '{"points":[[0,0],[3,0],[0,4]],"q":8}' --db research.sqlite3
python -m laap.tensor_geometry rational_product '{"x":"12/25"}' --db research.sqlite3
python -m laap.tensor_geometry flattening_rank '{"shape":[2,2,2],"entries":[[[0,0,0],1],[[1,1,1],1]],"left_axes":[0]}' --db research.sqlite3
python -m pytest tests/test_tensor_geometry.py -q
```

Expected mathematical outputs respectively: 18, 1, and rank lower bound 2.

## Integration contract

Use ResearchLedger.run(kind, inputs) as an allowlisted internal research action.
The resulting envelope contains version, kind, inputs, output, proof_status,
and SHA-256 content ID. Store it as experiment evidence only, not verified proof.
ResearchLedger.replay(id) checks recomputation against the persisted record.
A content hash detects ordinary corruption, not authenticity against a writer
who can change both records and hashes. Cross-machine floating point results
can differ; pin environment for numerical reproducibility.

Next connect the existing V4 Research Job -> Worker -> Evidence -> Reflection
chain (docs/LAAP_V4_COGNITIVE_RUNTIME.md). Do not bypass authority or evidence
gates. Add a separate read-only API adapter before exposing a UI. Do not accept
untrusted raw CLI inputs on a network endpoint: enforce schema, payload size,
timeouts, worker isolation and authentication first.

## Research program

1. Source audit: ingest original versioned preprints with SHA-256 hashes,
   exact definitions, theorem statements, dependencies and review status.
2. Formalize classical invariants and rational product formula in Lean;
   independently verify any proposed spectral construction.
3. Add general-dimensional mean width estimation with confidence intervals;
   distinguish approximations from certified bounds.
4. Add tensor-network IR, contraction-order search and measured baseline
   comparisons. A flattening rank bound is not an operation-count bound.
5. Evaluate candidate geometry objectives for LAAP Nexus and HEP against
   standard contraction and communication baselines. No deployment without
   correctness, performance and resource gates.
6. Connect MUG research graph, worker, formal verifier and research UI.

## Current limitations

Only planar point sets and bounded small rational/integer experiments are
implemented. No general spectral optimizer, p-adic tensor geometry proof,
Lean bridge, remote service, frontend or model training is included yet.
The source review is not part of this first module.
