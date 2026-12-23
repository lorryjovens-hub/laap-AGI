# V3.3 AI Proof Mining Engine

V3.3 transforms AI-generated mathematical research from documents into computable proof patterns.

Pipeline:
AI artifact -> parser -> claims -> proof nodes -> dependency graph -> strategy mining -> technique mining -> proof pattern -> MUG projection -> cross-proof analogy -> discovery signals -> Frontier Engine.

Trust boundary:
Proof mining is analysis, not verification. A mined pattern never changes theorem status and never creates VERIFIED evidence. Only authoritative verification paths, such as the Lean kernel evidence contract, may promote a theorem.

Discovery:
Cross-proof analogy searches for recurring combinations of strategies and techniques. High-similarity pairs become KnowledgeGap and DiscoverySignal candidates and can enter the existing discovery/frontier pipeline.

Production next steps:
1. Replace heuristic text parsing with Lean AST and declaration extraction.
2. Connect theorem dependency graphs to Mathlib import and declaration graphs.
3. Store proof-pattern embeddings in the vector index.
4. Run independent Lean reproduction jobs in the research scheduler.
5. Feed counterexamples and failures back into pattern confidence.
6. Add multi-model disagreement analysis.
