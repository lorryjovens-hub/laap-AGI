# MUG V2.3 — Mathematical Research Benchmark

V2.3 introduces a reproducible evaluation layer for the Mathematical Research OS.

## Capability suites

- theorem retrieval
- counterexample search
- proof search
- formalization
- conjecture generation
- discovery ranking
- failure recovery

Each run is pinned to a corpus revision. Results receive a deterministic SHA-256
digest so evaluation outputs can be compared across model/runtime versions.

## Metrics

- pass rate
- recall@k
- mean normalized score
- regression gate
- result digest

The benchmark measures system behavior. It does not establish mathematical truth or
mathematical novelty.

## Architecture

Dataset -> BenchmarkCase -> Research Runtime -> Result -> Metrics -> Regression Gate -> Durable Run

Future versions should add versioned public suites, Lean execution-backed proof cases,
resource accounting, model/provider metadata, and capability growth curves.
