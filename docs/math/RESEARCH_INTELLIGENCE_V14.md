# LAAP Mathematical Research OS V1.4

V1.4 introduces the read-side **Research Intelligence** layer.

## Architecture

```
Canonical Graph
      |
      +--> GraphQueryService
      |
Formal Theorem Graph
      |
      +--> Formal RAG
      |
      v
ResearchIntelligence
      |
      +--> bounded context
      +--> provenance
      +--> graph neighborhood
      +--> formal declarations
      v
Research API
      |
      v
Frontend / Research Agent
```

## Trust boundary

Research Intelligence is a retrieval/orchestration layer. It does not:
- promote a claim to VERIFIED;
- manufacture provenance;
- treat embeddings as canonical identity;
- treat graph edges as proofs;
- execute Lean.

Formal verification remains exclusively downstream at the Lean environment/kernel boundary.

## Production safeguards

- bounded query/depth limits;
- deterministic source ordering;
- explicit provenance records;
- read-side graph access;
- partial-failure warnings instead of silent failure;
- no direct frontend database access;
- stable API contracts.

## Intended next stage

V1.5 should connect this layer to:
1. real source-specific provenance resolution;
2. authenticated research sessions;
3. asynchronous research jobs;
4. evidence bundles and citation export;
5. graph visualization tiles;
6. evaluation and observability.
