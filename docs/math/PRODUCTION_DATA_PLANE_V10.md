# LAAP Mathematical Research OS V1.0 — Production Data Plane

V1.0 turns the federation contracts into a production-oriented data plane.

## Architecture

source -> HTTP/Git connector -> raw artifact -> normalized record -> canonical identity -> provenance -> PostgreSQL -> graph/RAG/formal verification

## Guarantees

- Raw bytes are immutable and addressed by SHA-256.
- Every normalized record keeps source identity and provenance.
- Canonical identity is deterministic and is never treated as proof.
- Ingestion runs have UUIDs, cursor before/after, counters and terminal status.
- Failed records can enter a dead-letter sink without stopping a batch.
- Duplicate canonical records are suppressed within a run.
- HTTP retries are bounded and honor Retry-After for 429 and 5xx.
- The source layer does not bypass licenses, terms, rate limits or access controls.

## Source adapters

The connector layer supports generic JSON APIs, arXiv Atom, and GitHub-hosted repositories. The catalog remains the registry of intended sources. Production jobs should pin immutable revisions.

## Database

production.sql adds source, raw artifact, normalized record, identity-link, ingestion-run and dead-letter tables without replacing the canonical mathematical entity/edge schema.

## Operational requirements

1. PostgreSQL for durable metadata and S3-compatible object storage for large raw artifacts.
2. Per-source quotas and concurrency limits.
3. Immutable Git revisions for formal corpora.
4. License and retrieval timestamp recording.
5. Provenance on every promotion into canonical objects.
6. Strict separation between imported facts and model-generated claims.
7. Metrics and alerts for latency, error rate, cursor stalls and dead-letter growth.

This release is the production data-plane foundation; it does not claim that all public mathematical corpora have already been crawled.
