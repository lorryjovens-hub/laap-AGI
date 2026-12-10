from __future__ import annotations
from dataclasses import dataclass
from ..model_harness.models import MathTaskType, ModelRequest
from .models import ModelCapabilityProfile, ModelPerformance

@dataclass(frozen=True)
class ModelSelection:
    model_id: str
    score: float
    rationale: tuple[str,...]

class ModelFabric:
    def __init__(self, profiles=(), performance=()):
        self.profiles={p.model_id:p for p in profiles}
        self.performance={(p.model_id,p.task_type):p for p in performance}

    def register(self, profile: ModelCapabilityProfile)->None:
        if profile.model_id in self.profiles: raise ValueError("model already registered")
        if not 0<=profile.quality_prior<=1 or not 0<=profile.reliability_prior<=1: raise ValueError("priors must be in [0,1]")
        self.profiles[profile.model_id]=profile

    def record(self, perf: ModelPerformance)->None:
        self.performance[(perf.model_id,perf.task_type)]=perf

    def select(self, request: ModelRequest, *, preferred: str|None=None, max_cost: float|None=None,
               max_latency_ms: float|None=None)->ModelSelection:
        candidates=[]
        for p in self.profiles.values():
            if request.task_type not in p.task_types: continue
            if request.formal_system and p.formal_systems and request.formal_system not in p.formal_systems: continue
            if p.max_context_tokens and len(request.context)>p.max_context_tokens*4: continue
            if max_cost is not None and p.cost_per_1k_tokens*(request.max_tokens/1000)>max_cost: continue
            if max_latency_ms is not None and p.latency_prior_ms>max_latency_ms: continue
            perf=self.performance.get((p.model_id,request.task_type))
            sr=perf.success_rate if perf and perf.attempts else p.reliability_prior
            vr=perf.verification_rate if perf and perf.attempts else p.quality_prior
            latency=(perf.mean_latency_ms if perf and perf.attempts else p.latency_prior_ms)
            score=.45*vr+.30*sr+.15*p.quality_prior+.10*p.reliability_prior
            if max_latency_ms and latency>max_latency_ms: score-=.15
            if preferred and p.model_id==preferred: score+=.05
            rationale=(f"verification_signal={vr:.3f}",f"success_rate={sr:.3f}",f"quality_prior={p.quality_prior:.3f}",f"latency_ms={latency:.1f}")
            candidates.append(ModelSelection(p.model_id,score,rationale))
        if not candidates: raise LookupError("no model satisfies task/capability/budget constraints")
        return max(candidates,key=lambda x:(x.score,x.model_id))
