# LAAP Mathematical Research OS V0.9 — Global Mathematical Data Federation

V0.9 establishes the federation control plane for public mathematical research sources.

source -> connector -> cursor -> ingestion -> normalization -> canonical objects -> provenance -> graph

Initial catalog:
- OpenAlex — scholarly graph
- arXiv — research archive
- OEIS — mathematical sequences
- LMFDB — structured mathematical objects
- Mathlib — formal mathematics
- Formal Conjectures — formalized research conjectures
- miniF2F — formal theorem-proving benchmark

The catalog is metadata only at this stage. Production crawling remains connector-specific and must respect each source's API, license, terms, rate limits, and revision semantics.

Every checkpoint binds source_id + source_revision + cursor + accepted_count into a SHA-256 audit identity.

V1.0 should add production connectors, durable job state, raw artifacts, normalization adapters, source-specific rate limiting, and canonical mathematical identity resolution.
