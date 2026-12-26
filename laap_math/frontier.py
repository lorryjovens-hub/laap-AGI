from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from .models import MathEntity

@dataclass(frozen=True)
class FrontierSignal:
    topic: str
    open_claims: int
    recent_entities: int
    formalized_entities: int
    score: float

class ResearchFrontier:
    def score(self, entities: Iterable[MathEntity]) -> tuple[FrontierSignal, ...]:
        groups: dict[str, list[MathEntity]] = {}
        for entity in entities:
            topic = str(entity.metadata.get("topic", "unknown"))
            groups.setdefault(topic, []).append(entity)
        signals = []
        for topic, items in groups.items():
            open_claims = sum(e.type.value == "conjecture" and e.status.value in {"open", "proposed"} for e in items)
            recent = len(items)
            formalized = sum(bool(e.metadata.get("formal_declaration_id")) for e in items)
            score = (2.0 * open_claims + recent) / max(1.0, 1.0 + formalized)
            signals.append(FrontierSignal(topic, open_claims, recent, formalized, score))
        return tuple(sorted(signals, key=lambda x: (-x.score, x.topic)))


# V2.9 research frontier ranking
from dataclasses import dataclass as _dataclass
from typing import Mapping as _Mapping
from .discovery_engine import DiscoveryCandidate, CandidateGenerator

@_dataclass(frozen=True)
class FrontierScore:
    candidate_id: str
    total: float
    components: _Mapping[str,float]
    rationale: tuple[str,...]=()

class FrontierEngine:
    def score(self,candidate:DiscoveryCandidate,*,failure_count:int=0,duplicate_count:int=0,model_fit:float=.5,experimentability:float=.5)->FrontierScore:
        s=candidate.scores; clamp=lambda x:max(0.,min(1.,float(x)))
        known=clamp(failure_count/5); dup=clamp(duplicate_count/3); model=clamp(model_fit); exp=clamp(experimentability)
        total=(.16*s.get("frontier_relevance",0)+.13*s.get("novelty",0)+.13*s.get("formalizability",0)+.13*s.get("tractability",0)+.13*s.get("information_gain",0)+.10*s.get("evidence_density",0)+.10*exp+.08*model-.05*s.get("counterexample_risk",0)-.05*known-.04*dup-.03*s.get("duplication_penalty",0)-.02*s.get("failure_penalty",0))
        return FrontierScore(candidate.candidate_id,max(0.,total),{"base":CandidateGenerator._total(s),"experimentability":exp,"model_fit":model,"known_failure_penalty":known,"duplicate_penalty":dup},(f"known_failures={failure_count}",f"model_fit={model:.3f}",f"experimentability={exp:.3f}"))
    def rank(self,candidates:Iterable[DiscoveryCandidate],*,failure_counts:_Mapping[str,int]|None=None,duplicate_counts:_Mapping[str,int]|None=None,model_fit:_Mapping[str,float]|None=None,experimentability:_Mapping[str,float]|None=None,limit:int=50)->tuple[FrontierScore,...]:
        fc=failure_counts or {}; dc=duplicate_counts or {}; mf=model_fit or {}; ex=experimentability or {}
        ranked=[self.score(c,failure_count=fc.get(c.candidate_id,0),duplicate_count=dc.get(c.candidate_id,0),model_fit=mf.get(c.candidate_id,.5),experimentability=ex.get(c.candidate_id,.5)) for c in candidates]
        return tuple(sorted(ranked,key=lambda x:(-x.total,x.candidate_id))[:limit])
