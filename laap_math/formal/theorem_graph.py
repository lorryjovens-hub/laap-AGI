from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable
from .models import FormalDeclaration

class FormalRelation(StrEnum):
    DEPENDS_ON = "depends_on"
    IMPORTS = "imports"
    SPECIALIZES = "specializes"
    GENERALIZES = "generalizes"
    PROVES = "proves"

@dataclass(frozen=True)
class TheoremNode:
    declaration: FormalDeclaration
    source_id: str | None = None
    tags: tuple[str, ...] = ()

@dataclass(frozen=True)
class TheoremEdge:
    source: str
    target: str
    relation: FormalRelation

class FormalTheoremGraph:
    """Canonical theorem/dependency graph. Search indexes are derived state."""
    def __init__(self) -> None:
        self.nodes: dict[str, TheoremNode] = {}
        self.edges: set[TheoremEdge] = set()

    def add(self, declaration: FormalDeclaration, *, source_id: str | None = None,
            tags: Iterable[str] = ()) -> None:
        self.nodes[declaration.declaration_id] = TheoremNode(
            declaration, source_id, tuple(sorted(set(tags))))
        for dependency in declaration.dependencies:
            self.edges.add(TheoremEdge(
                declaration.declaration_id, dependency, FormalRelation.DEPENDS_ON))

    def dependencies(self, declaration_id: str, transitive: bool = False) -> tuple[TheoremNode, ...]:
        direct = {e.target for e in self.edges
                  if e.source == declaration_id and e.relation == FormalRelation.DEPENDS_ON}
        if transitive:
            seen: set[str] = set()
            stack = list(direct)
            while stack:
                current = stack.pop()
                if current in seen:
                    continue
                seen.add(current)
                stack.extend(e.target for e in self.edges
                             if e.source == current and e.relation == FormalRelation.DEPENDS_ON)
            direct = seen
        return tuple(self.nodes[k] for k in sorted(direct) if k in self.nodes)

    def dependents(self, declaration_id: str) -> tuple[TheoremNode, ...]:
        ids = {e.source for e in self.edges
               if e.target == declaration_id and e.relation == FormalRelation.DEPENDS_ON}
        return tuple(self.nodes[k] for k in sorted(ids))

    def verified(self) -> tuple[TheoremNode, ...]:
        return tuple(self.nodes[k] for k in sorted(self.nodes)
                     if self.nodes[k].declaration.proof_status.value == "kernel_verified")
