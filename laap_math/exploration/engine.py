from __future__ import annotations
from dataclasses import dataclass
from .domains import Domain,DOMAIN_PROFILES
from .models import ResearchQuestion,ExplorationPlan,ExplorationResult,ResearchMethod,ExplorationStatus
from .planner import MultidisciplinaryPlanner
@dataclass
class ExplorationEngine:
    planner:MultidisciplinaryPlanner
    def create_question(self,title:str,statement:str,domains:list[Domain],methods:list[ResearchMethod])->ResearchQuestion:
        if not domains: raise ValueError("at least one research domain is required")
        if len(set(domains))!=len(domains): raise ValueError("research domains must be unique")
        for d in domains:
            if d not in DOMAIN_PROFILES: raise ValueError(f"unsupported domain: {d}")
        return ResearchQuestion("rq:"+title.lower().replace(" ","-")[:48],title,statement,tuple(domains),tuple(methods))
    def plan(self,q:ResearchQuestion)->ExplorationPlan:return self.planner.plan(q)
    def synthesize(self,plan:ExplorationPlan,results:list[ExplorationResult])->dict:
        accepted=[r for r in results if r.status==ExplorationStatus.EVIDENCE_READY and r.evidence_refs]
        return {"question_id":plan.question_id,"domains":list(plan.domain_roles),"accepted_results":len(accepted),"claims":[c for r in accepted for c in r.claims],"evidence_refs":[e for r in accepted for e in r.evidence_refs],"confidence":(sum(r.confidence for r in accepted)/len(accepted) if accepted else 0.0)}
