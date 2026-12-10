# V1.1 Global Mathematical Corpus Ingestion

V1.1 upgrades the V1.0 data plane into an incremental synchronization layer.

## Runtime

source catalog -> source policy -> scheduler/rate gate -> durable checkpoint -> connector -> raw/normalized ingestion -> dead-letter -> checkpoint commit

A checkpoint is committed only after the ingestion run completes. A failed run therefore does not advance the durable cursor.

## Production properties

- per-source maximum records per run
- per-source minimum interval
- failure circuit breaker
- revision-aware checkpoints
- PostgreSQL checkpoint persistence
- in-memory checkpoint implementation for tests
- deterministic resume from the last successful cursor
- source revision changes reset the cursor rather than mixing incompatible datasets

## Initial federation targets

The existing catalog covers OpenAlex, arXiv, OEIS, LMFDB, Mathlib, Formal Conjectures and miniF2F. V1.1 provides the runtime needed to connect those source-specific adapters safely; it does not claim that every source has a universal API or identical cursor semantics.

## Operational rule

For formal repositories, use immutable Git commit SHAs. For APIs, persist the source's documented cursor/page semantics and the exact retrieval timestamp. Source-specific license and rate-limit requirements must be configured before enabling a production job.
