from __future__ import annotations
from collections import Counter
from typing import Iterable
from .failure_graph import FailureGraph
from .frontier import FrontierEngine, FrontierScore
from .discovery_engine import DiscoveryCandidate
class FrontierFeedback:
    def __init__(self, failure_graph: FailureGraph): self.failure_graph=failure_graph
    def failure_counts(self,candidates:Iterable[DiscoveryCandidate])->dict[str,int]:
        cs=tuple(candidates); counts=Counter(); records=getattr(self.failure_graph,"records",None)
        if records is None: records=getattr(self.failure_graph,"failures",{})
        records=records.values() if hasattr(records,"values") else records
        for failure in records:
            run_id=getattr(failure,"run_id",None)
            for c in cs:
                if run_id==c.candidate_id or (run_id and c.candidate_id in run_id): counts[c.candidate_id]+=1
        return dict(counts)
    def rank(self,candidates:Iterable[DiscoveryCandidate],engine:FrontierEngine|None=None,limit:int=50)->tuple[FrontierScore,...]:
        cs=tuple(candidates); return (engine or FrontierEngine()).rank(cs,failure_counts=self.failure_counts(cs),limit=limit)
