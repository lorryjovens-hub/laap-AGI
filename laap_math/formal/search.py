from __future__ import annotations
import re
from dataclasses import dataclass
from .theorem_graph import FormalTheoremGraph

_TOKEN = re.compile(r"[A-Za-z0-9_.'\\]+")

@dataclass(frozen=True)
class TheoremSearchHit:
    declaration_id: str
    score: float
    name: str
    statement: str
    proof_status: str
    dependencies: tuple[str, ...]

class FormalTheoremSearch:
    """Deterministic lexical retrieval; semantic indexes remain derived."""
    def __init__(self, graph: FormalTheoremGraph) -> None:
        self.graph = graph

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {t.lower() for t in _TOKEN.findall(text)}

    def search(self, query: str, *, limit: int = 20,
               verified_only: bool = False) -> tuple[TheoremSearchHit, ...]:
        q = self._tokens(query)
        if not q:
            return ()
        hits = []
        for node in self.graph.nodes.values():
            d = node.declaration
            if verified_only and d.proof_status.value != "kernel_verified":
                continue
            score = 0.0
            for value, weight in ((d.name, 3.0), (d.statement, 2.0),
                                  (" ".join(node.tags), 1.0)):
                score += weight * len(q & self._tokens(value))
            if score:
                hits.append(TheoremSearchHit(
                    d.declaration_id, score, d.name, d.statement,
                    d.proof_status.value, d.dependencies))
        hits.sort(key=lambda x: (-x.score, x.declaration_id))
        return tuple(hits[:max(1, limit)])
