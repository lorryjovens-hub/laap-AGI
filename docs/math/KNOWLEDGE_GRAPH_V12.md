# LAAP Mathematical Knowledge Graph V1.2

V1.2 turns the V1.1 federation into a canonical, queryable mathematical knowledge graph.

## Pipeline
source -> raw artifact -> normalized record -> identity resolution -> canonical node -> relation edges -> graph store -> query/RAG/research agent

## Trust model
- Exact identifiers are preferred: DOI, OEIS ID, LMFDB label, arXiv ID, formal declaration ID and immutable Git identity.
- Fingerprint matching is a candidate mechanism, not proof.
- Ambiguous identities are never silently merged.
- Graph edges retain provenance hashes.
- Graph status is research metadata; it is not Lean kernel verification.
- Formal theorem dependencies remain compatible with the dedicated formal theorem graph.

## Production schema
math_graph_node, math_graph_edge, math_graph_conflict, and math_graph_snapshot provide durable persistence and audit hooks.

## Next integration
V1.3 should connect graph writes to the production ingestion runner, add source-specific identity adapters, materialize formal theorem dependencies, add graph snapshots/change logs, and expose API endpoints consumed by the Research OS frontend.
