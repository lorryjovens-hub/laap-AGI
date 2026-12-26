"""V2.2 provenance-first mathematical discovery engine."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
import hashlib, json
from typing import Any, Iterable, Mapping

class DiscoveryStrategy(str, Enum):
    UNPROVED_CLAIM="unproved_claim"; CONTRADICTION="contradiction"; GENERALIZATION="generalization"; ANALOGY="analogy"; MISSING_LINK="missing_link"

class CandidateState(str, Enum):
    PROPOSED="proposed"; TRIAGED="triaged"; ACTIVE="active"; REFUTED="refuted"; FORMALIZING="formalizing"; VERIFIED="verified"; REJECTED="rejected"

@dataclass(frozen=True)
class KnowledgeGap:
    gap_id: str; kind: str; subject: str; description: str
    source_ids: tuple[str,...]=()
    metadata: Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class DiscoverySignal:
    signal_id: str; strategy: DiscoveryStrategy; subject_ids: tuple[str,...]; description: str
    strength: float=0.0; metadata: Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class DiscoveryCandidate:
    candidate_id: str; statement: str; strategy: DiscoveryStrategy; state: CandidateState
    source_signals: tuple[str,...]; provenance: tuple[str,...]; scores: Mapping[str,float]
    fingerprint: str; metadata: Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class DiscoveryDecision:
    candidate_id: str; action: str; rationale: str; score: float
    evidence_ids: tuple[str,...]=(); actor: str="discovery-engine"

def _clamp(x: float) -> float: return max(0.0,min(1.0,float(x)))

def _fingerprint(statement: str,strategy: DiscoveryStrategy)->str:
    p=json.dumps({"statement":" ".join(statement.split()),"strategy":strategy.value},sort_keys=True,separators=(",",":"))
    return hashlib.sha256(p.encode()).hexdigest()

class CandidateGenerator:
    def __init__(self,corpus_revision: str="unknown"):
        if not corpus_revision.strip(): raise ValueError("corpus_revision must not be empty")
        self.corpus_revision=corpus_revision
    def generate(self,gaps: Iterable[KnowledgeGap],signals: Iterable[DiscoverySignal],limit:int=100)->tuple[DiscoveryCandidate,...]:
        if not 1<=limit<=1000: raise ValueError("limit must be between 1 and 1000")
        by_id={g.gap_id:g for g in gaps}; out={}
        for s in signals:
            if not 0<=s.strength<=1: raise ValueError("signal strength must be in [0,1]")
            related=[by_id[x] for x in s.subject_ids if x in by_id]
            if not related: continue
            statement=str(s.metadata.get("statement") or f"Investigate whether the relation suggested by {', '.join(g.subject for g in related[:3])} holds under the stated assumptions.").strip()
            fp=_fingerprint(statement,s.strategy); cid="cand_"+fp[:24]
            scores=self._score(s,related)
            c=DiscoveryCandidate(cid,statement,s.strategy,CandidateState.PROPOSED,(s.signal_id,),
                tuple(sorted(set(s.metadata.get("provenance",())))),scores,fp,
                {"corpus_revision":self.corpus_revision,"gap_ids":tuple(g.gap_id for g in related)})
            if cid not in out or self._total(scores)>self._total(out[cid].scores): out[cid]=c
        return tuple(sorted(out.values(),key=lambda c:(-self._total(c.scores),c.candidate_id))[:limit])
    def _score(self,s,gaps):
        m=lambda k,d:_clamp(float(s.metadata.get(k,d)))
        return {"frontier_relevance":_clamp(s.strength),"novelty":m("novelty",.5),"formalizability":m("formalizability",.5),
                "tractability":m("tractability",.5),"information_gain":m("information_gain",.5),
                "counterexample_risk":m("counterexample_risk",.5),"evidence_density":m("evidence_density",min(1,len(gaps)/5)),
                "duplication_penalty":m("duplication_penalty",0),"failure_penalty":m("failure_penalty",0)}
    @staticmethod
    def _total(s):
        return .20*s.get("frontier_relevance",.5)+.15*s.get("novelty",.5)+.15*s.get("formalizability",.5)+.15*s.get("tractability",.5)+.15*s.get("information_gain",.5)+.10*s.get("evidence_density",.5)-.05*s.get("counterexample_risk",.5)-.03*s.get("duplication_penalty",0)-.02*s.get("failure_penalty",0)

class DiscoveryEngineV22:
    _transitions={CandidateState.PROPOSED:{CandidateState.TRIAGED,CandidateState.REJECTED},
        CandidateState.TRIAGED:{CandidateState.ACTIVE,CandidateState.REJECTED,CandidateState.REFUTED},
        CandidateState.ACTIVE:{CandidateState.REFUTED,CandidateState.FORMALIZING,CandidateState.REJECTED},
        CandidateState.FORMALIZING:{CandidateState.VERIFIED,CandidateState.REFUTED,CandidateState.REJECTED},
        CandidateState.VERIFIED:{CandidateState.REJECTED},CandidateState.REFUTED:{CandidateState.REJECTED},CandidateState.REJECTED:set()}
    def __init__(self,candidates:Iterable[DiscoveryCandidate]=()):
        self.candidates={c.candidate_id:c for c in candidates}; self.decisions=[]
    def add(self,c):
        return self.candidates.setdefault(c.candidate_id,c)
    def triage(self,candidate_id,action,rationale,evidence_ids=(),actor="discovery-engine"):
        if candidate_id not in self.candidates: raise KeyError(candidate_id)
        c=self.candidates[candidate_id]
        try: new=CandidateState(action)
        except ValueError as exc: raise ValueError(f"invalid candidate action: {action}") from exc
        if new not in self._transitions[c.state]: raise ValueError(f"invalid candidate transition: {c.state.value}->{new.value}")
        self.candidates[candidate_id]=DiscoveryCandidate(c.candidate_id,c.statement,c.strategy,new,c.source_signals,c.provenance,c.scores,c.fingerprint,c.metadata)
        d=DiscoveryDecision(candidate_id,action,rationale,CandidateGenerator._total(c.scores),tuple(evidence_ids),actor); self.decisions.append(d); return d
    def frontier(self,limit=50):
        active=[c for c in self.candidates.values() if c.state in {CandidateState.PROPOSED,CandidateState.TRIAGED,CandidateState.ACTIVE}]
        return tuple(sorted(active,key=lambda c:(-CandidateGenerator._total(c.scores),c.candidate_id))[:limit])
