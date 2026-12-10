# Global Mathematics Source Registry

This registry defines the first federation targets. Network clients are intentionally
kept outside the canonical model so each provider can evolve independently.

| ID | Plane | Role |
|---|---|---|
| openalex | research | global works, authors, topics, citations |
| arxiv | research | live preprint stream, especially math categories |
| oeis | object | integer sequences and references |
| lmfdb | object | structured arithmetic/math objects |
| mathlib | formal | Lean declarations and dependencies |
| formal-conjectures | problem/formal | formalized conjectures and benchmarks |
| openai-math | formal/research | public AI-generated/formalized mathematics |
| anthropic-formal-math | formal/research | public Lean formalizations |

Every imported record must retain source identity, URI, hash, retrieval time,
license metadata where available, and parser version. Provider records are evidence,
not automatically verified mathematical truth.
