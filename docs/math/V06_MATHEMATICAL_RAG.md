# LAAP Mathematical Research OS V0.6

V0.6 upgrades the V0.5 observable workspace into a retrieval substrate.

## Core
- RAGIndex: canonical mathematical entities become searchable documents.
- Lexical + vector fusion: reciprocal-rank style fusion without vendor coupling.
- GraphRAG: retrieval expands through canonical graph relations.
- TheoremRetriever: formal declarations are queried separately from research claims.
- Literature federation: provider-neutral records for papers and external sources.
- Verification firewall: retrieval never changes truth status.
- Canonical source of truth: embeddings are derived indexes and can always be rebuilt.

## Embeddings
HashEmbedding is deterministic and dependency-free. It is a development baseline, not a semantic embedding model. Production deployments should inject an embedding provider and persist vectors in pgvector or another vector store.

## API
- GET /api/v1/search?q=...
- GET /api/v1/theorems?q=...
- GET /api/v1/literature?q=...
- GET /api/v1/entities/{id}
- GET /api/v1/dashboard

## V0.7
Live literature connectors, persistent vector indexes, query planning/reranking, citation/provenance fusion, and streaming research runs.
