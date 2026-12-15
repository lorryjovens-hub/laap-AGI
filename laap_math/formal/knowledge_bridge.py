"""Bridge canonical knowledge graph records to the formal theorem graph."""
from __future__ import annotations
from dataclasses import dataclass
from .theorem_graph import FormalTheoremGraph, FormalRelation
from .models import FormalDeclaration
from ..graph_store import GraphEdge

@dataclass(frozen=True)
class FormalBridgeResult:
    declaration_id: str
    dependencies_added: int

class FormalKnowledgeBridge:
    def apply(self, graph: FormalTheoremGraph, declaration: FormalDeclaration,
              source_id: str | None = None) -> tuple[FormalBridgeResult, tuple[GraphEdge,...]]:
        graph.add(declaration, source_id=source_id)
        edges=tuple(
            GraphEdge(declaration.declaration_id, FormalRelation.DEPENDS_ON.value,
                      dependency, 1.0, source_id or "formal")
            for dependency in declaration.dependencies
        )
        return FormalBridgeResult(declaration.declaration_id,len(edges)), edges
