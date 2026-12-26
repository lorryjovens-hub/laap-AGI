from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class IdentityCandidate:
    canonical_id: str
    source_id: str
    external_id: str
    score: float
    method: str

@dataclass(frozen=True)
class Resolution:
    external_id: str
    canonical_id: str | None
    confidence: float
    ambiguous: bool
    candidates: tuple[IdentityCandidate,...]

class DeterministicEntityResolver:
    """Conservative resolver: exact canonical/source identity wins; ambiguity is preserved."""
    def resolve(self, external_id: str, candidates: Iterable[IdentityCandidate], threshold: float=0.98) -> Resolution:
        rows=tuple(sorted(candidates,key=lambda c:(-c.score,c.canonical_id,c.source_id,c.external_id)))
        if not rows: return Resolution(external_id,None,0.0,False,())
        top=rows[0]
        tied=len(rows)>1 and abs(top.score-rows[1].score)<1e-9
        if tied or top.score < threshold:
            return Resolution(external_id,None,top.score,tied,rows)
        return Resolution(external_id,top.canonical_id,top.score,False,rows)
