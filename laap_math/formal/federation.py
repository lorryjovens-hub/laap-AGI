from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Iterable


class FormalSourceKind(StrEnum):
    LIBRARY = "library"
    BENCHMARK = "benchmark"
    CONJECTURE = "conjecture"
    PROJECT = "project"
    GENERATED = "generated"


@dataclass(frozen=True)
class FormalSource:
    source_id: str
    kind: FormalSourceKind
    repository: str
    revision: str
    name: str = ""
    license: str | None = None
    modules: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)


class FormalSourceRegistry:
    """Registry of immutable formal-mathematics source identities.

    Source records are metadata only; imported declarations remain canonical
    mathematical objects and retain their source provenance.
    """

    def __init__(self, sources: Iterable[FormalSource] = ()) -> None:
        self._sources: dict[str, FormalSource] = {}
        for source in sources:
            self.register(source)

    def register(self, source: FormalSource) -> None:
        if not source.source_id.strip():
            raise ValueError("source_id is required")
        if not source.revision.strip():
            raise ValueError("formal source revision must be immutable")
        self._sources[source.source_id] = source

    def get(self, source_id: str) -> FormalSource | None:
        return self._sources.get(source_id)

    def all(self) -> tuple[FormalSource, ...]:
        return tuple(self._sources[k] for k in sorted(self._sources))

    def by_kind(self, kind: FormalSourceKind) -> tuple[FormalSource, ...]:
        return tuple(s for s in self.all() if s.kind == kind)
