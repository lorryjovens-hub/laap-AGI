from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol
from .ingestion import DeclarationRecord, FormalCorpusIndex
from .theorem_graph import FormalTheoremGraph

class VectorProvider(Protocol):
    def similarity(self, query: str, text: str) -> float: ...

@dataclass(frozen=True)
class RetrievalCandidate:
    declaration_id: str
    lexical_score: float
    graph_score: float
    vector_score: float = 0.0
    @property
    def score(self) -> float:
        return self.lexical_score + self.graph_score + self.vector_score

@dataclass
class HybridFormalRetriever:
    corpus: FormalCorpusIndex
    graph: FormalTheoremGraph
    vector_provider: VectorProvider | None = None

    def retrieve(self, query: str, limit: int = 8):
        q = query.casefold()
        hits = []
        for r in self.corpus.records.values():
            lexical = 2.0 if q == r.name.casefold() else (1.0 if q in r.name.casefold() else 0.0)
            if q in r.statement.casefold(): lexical += 0.5
            vector = self.vector_provider.similarity(query, r.statement) if self.vector_provider else 0.0
            if lexical > 0.0 or vector > 0.0:\n                hits.append(RetrievalCandidate(r.declaration_id, lexical, 0.0, vector))
        return sorted(hits, key=lambda x: (-x.score, x.declaration_id))[:limit]

    def neighborhood(self, declaration_id: str, depth: int = 1):
        if declaration_id not in self.graph.nodes: return {declaration_id}
        result, frontier = {declaration_id}, {declaration_id}
        for _ in range(depth):
            nxt = set()
            for current in frontier:
                nxt.update(n.declaration.declaration_id for n in self.graph.dependencies(current))
                nxt.update(n.declaration.declaration_id for n in self.graph.dependents(current))
            nxt -= result
            result.update(nxt); frontier = nxt
            if not frontier: break
        return result

@dataclass(frozen=True)
class RAGContext:
    query: str
    primary: tuple[DeclarationRecord, ...]
    neighborhood: tuple[DeclarationRecord, ...]

class RAGContextBuilder:
    def __init__(self, corpus, retriever): self.corpus, self.retriever = corpus, retriever
    def build(self, query: str, limit: int = 5, neighborhood_depth: int = 1):
        hits = self.retriever.retrieve(query, limit)
        primary = tuple(self.corpus.records[h.declaration_id] for h in hits if h.declaration_id in self.corpus.records)
        ids = set()
        for r in primary: ids.update(self.retriever.neighborhood(r.declaration_id, neighborhood_depth))
        primary_ids = {r.declaration_id for r in primary}
        related = tuple(self.corpus.records[i] for i in sorted(ids) if i in self.corpus.records and i not in primary_ids)
        return RAGContext(query, primary, related)
