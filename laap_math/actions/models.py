from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

class ActionKind(StrEnum):
    SEARCH="SEARCH"; RETRIEVE="RETRIEVE"; QUERY_GRAPH="QUERY_GRAPH"; FORMULATE="FORMULATE"
    CALCULATE="CALCULATE"; EXPERIMENT="EXPERIMENT"; FIND_COUNTEREXAMPLE="FIND_COUNTEREXAMPLE"
    FORMALIZE_LEAN="FORMALIZE_LEAN"; VERIFY="VERIFY"; REFLECT="REFLECT"; MEMORIZE="MEMORIZE"; STOP="STOP"

@dataclass(frozen=True)
class ResearchAction:
    kind: ActionKind
    arguments: dict[str,Any]=field(default_factory=dict)
    rationale: str=""
    action_id: str=""

@dataclass(frozen=True)
class ActionResult:
    action_id: str
    kind: ActionKind
    ok: bool
    output: Any=None
    error: str|None=None
    evidence: dict[str,Any]=field(default_factory=dict)
