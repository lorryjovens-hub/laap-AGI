# LAAP Math V0.4.1 — Data Infrastructure

V0.4.1 establishes the persistence and provenance boundary for the Mathematical
Universe. The domain model remains storage-independent.

## Layers

1. **Canonical model** — MathEntity, MathEdge, ResearchEpisode.
2. **Storage contract** — EntityStore / GraphStore protocols.
3. **Reference adapter** — MemoryStore for tests and local development.
4. **Relational persistence** — PostgreSQL schema with JSONB metadata and
   provenance records.
5. **Retrieval boundary** — lexical + graph expansion; vector retrieval is an
   adapter concern and pgvector remains optional.
6. **Provenance** — content hashes, source URI, source kind, license, parser
   version and retrieval timestamp.

## Design rules

- No external source is treated as authoritative without provenance.
- No generated claim becomes verified mathematics through ingestion.
- Raw source identity and normalized mathematical identity are separate.
- Embeddings are derived artifacts; canonical mathematical statements remain
  first-class records.
- Storage vendors can be replaced without changing the mathematical ontology.

## Next

V0.4.2 should implement ingestion connectors and a durable job ledger, followed
by PostgreSQL repository code, Alembic migrations, vector indexing, and a
formal-verification gateway.
