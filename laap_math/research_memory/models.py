from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

class MemoryKind(StrEnum):
    HYPOTHESIS="HYPOTHESIS"; EVIDENCE="EVIDENCE"; FAILURE="FAILURE"; COUNTEREXAMPLE="COUNTEREXAMPLE"
    PROOF_ATTEMPT="PROOF_ATTEMPT"; DECISION="DECISION"; INSIGHT="INSIGHT"

@dataclass(frozen=True)
class ResearchMemoryItem:
    id:str
    run_id:str
    kind:MemoryKind
    content:str
    confidence:float=0.0
    links:tuple[str,...]=()
    metadata:dict[str,Any]=field(default_factory=dict)
    created_at:datetime=field(default_factory=lambda:datetime.now(timezone.utc))

@dataclass(frozen=True)
class ResearchTrajectory:
    run_id:str
    problem_id:str
    objective:str
    items:tuple[ResearchMemoryItem,...]=()
