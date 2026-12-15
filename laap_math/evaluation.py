"""Regression evaluation contracts."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable,Iterable

@dataclass(frozen=True)
class EvaluationCase:
    case_id:str; query:str; expected_entity_ids:frozenset[str]=frozenset()

@dataclass(frozen=True)
class EvaluationResult:
    case_id:str; retrieved_ids:frozenset[str]; missing_ids:frozenset[str]; passed:bool

class ResearchEvaluator:
    def __init__(self,runner:Callable[[str],Iterable[dict]]): self.runner=runner
    def evaluate(self,cases):
        out=[]
        for c in cases:
            ids=frozenset(str(r.get("entity_id") or r.get("id")) for r in self.runner(c.query))
            missing=c.expected_entity_ids-ids
            out.append(EvaluationResult(c.case_id,ids,missing,not missing))
        return out
