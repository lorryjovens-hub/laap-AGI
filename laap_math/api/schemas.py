from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True)
class SearchRequest:
    query: str
    limit: int = 20
    expand_graph: bool = True
    def __post_init__(self) -> None:
        if not self.query.strip(): raise ValueError("query must not be empty")
        if not 1 <= self.limit <= 100: raise ValueError("limit must be between 1 and 100")

@dataclass(frozen=True)
class SearchResponse:
    hits: list[dict[str, Any]] = field(default_factory=list)

@dataclass(frozen=True)
class ResearchRunRequest:
    problem_id: str
    objective: str = "research"
    max_steps: int = 8
    def __post_init__(self) -> None:
        if not self.problem_id.strip(): raise ValueError("problem_id must not be empty")
        if not 1 <= self.max_steps <= 100: raise ValueError("max_steps must be between 1 and 100")
