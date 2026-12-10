"""Provider-neutral research intelligence orchestration for the Mathematical Research OS.

This layer composes canonical graph retrieval, formal theorem retrieval, provenance,
and bounded context construction. It is deliberately read-only: it never upgrades
claims or proof status.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable


@dataclass(frozen=True)
class ResearchSource:
    source_id: str
    kind: str
    revision: str
    provenance_hash: str | None = None


@dataclass(frozen=True)
class ResearchContext:
    query: str
    primary: tuple[dict[str, Any], ...]
    graph_edges: tuple[dict[str, Any], ...]
    formal_declarations: tuple[dict[str, Any], ...]
    sources: tuple[ResearchSource, ...]
    warnings: tuple[str, ...] = ()


class ResearchIntelligence:
    """Build bounded, provenance-aware context from existing read-side services."""

    def __init__(
        self,
        graph_service,
        search: Callable[[str, int], Iterable[dict[str, Any]]],
        formal_retriever=None,
    ) -> None:
        self.graph_service = graph_service
        self.search = search
        self.formal_retriever = formal_retriever

    @staticmethod
    def _sources(rows: Iterable[dict[str, Any]]) -> tuple[ResearchSource, ...]:
        result: dict[str, ResearchSource] = {}
        for row in rows:
            payload = row.get("payload") or {}
            for source in payload.get("sources", []) or []:
                if not isinstance(source, dict) or not source.get("source_id"):
                    continue
                item = ResearchSource(
                    source_id=str(source["source_id"]),
                    kind=str(source.get("kind", "unknown")),
                    revision=str(source.get("revision", "unknown")),
                    provenance_hash=source.get("provenance_hash"),
                )
                result[item.source_id] = item
        return tuple(result[k] for k in sorted(result))

    def build_context(
        self,
        query: str,
        limit: int = 8,
        depth: int = 1,
        formal_limit: int = 8,
    ) -> ResearchContext:
        if not query.strip():
            raise ValueError("query must not be empty")
        if not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        if not 0 <= depth <= 3:
            raise ValueError("depth must be between 0 and 3")
        if not 0 <= formal_limit <= 50:
            raise ValueError("formal_limit must be between 0 and 50")

        primary = tuple(self.search(query, limit))
        edges: list[dict[str, Any]] = []
        warnings: list[str] = []
        formal: list[dict[str, Any]] = []

        for row in primary:
            canonical_id = row.get("id") or row.get("canonical_id")
            if not canonical_id:
                continue
            try:
                edges.extend(self.graph_service.neighborhood(canonical_id, depth))
            except Exception as exc:
                warnings.append(f"graph retrieval failed for {canonical_id}: {type(exc).__name__}")

            declaration_id = row.get("formal_declaration_id")
            if declaration_id and self.formal_retriever and formal_limit:
                try:
                    hits = self.formal_retriever.retrieve(str(declaration_id), formal_limit)
                    formal.extend(
                        {"declaration_id": h.declaration_id, "score": h.score}
                        for h in hits
                    )
                except Exception:
                    warnings.append(f"formal retrieval failed for {canonical_id}")

        sources = self._sources(primary)
        return ResearchContext(
            query=query,
            primary=primary,
            graph_edges=tuple(edges),
            formal_declarations=tuple(formal),
            sources=sources,
            warnings=tuple(sorted(set(warnings))),
        )
