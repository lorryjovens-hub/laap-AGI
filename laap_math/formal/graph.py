from __future__ import annotations
from collections import defaultdict
from .models import FormalDeclaration

class ProofDependencyGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, FormalDeclaration] = {}
        self._deps: dict[str, set[str]] = defaultdict(set)
    def add(self, declaration: FormalDeclaration) -> None:
        self.nodes[declaration.declaration_id] = declaration
        self._deps[declaration.declaration_id].update(declaration.dependencies)
    def dependencies(self, declaration_id: str) -> tuple[FormalDeclaration, ...]:
        return tuple(self.nodes[d] for d in sorted(self._deps.get(declaration_id, ())) if d in self.nodes)
    def transitive_dependencies(self, declaration_id: str) -> tuple[FormalDeclaration, ...]:
        seen: set[str] = set()
        stack = list(self._deps.get(declaration_id, ()))
        while stack:
            current = stack.pop()
            if current in seen: continue
            seen.add(current)
            stack.extend(self._deps.get(current, ()))
        return tuple(self.nodes[d] for d in sorted(seen) if d in self.nodes)
