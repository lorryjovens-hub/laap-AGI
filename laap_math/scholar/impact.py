from __future__ import annotations
from .models import ImpactAssessment

class ImpactAnalyzer:
    def assess(self, discovery_id:str, *, novelty:float, evidence_strength:float,
               reproducibility:float, theoretical_relevance:float,
               algorithmic_relevance:float, affected_fields=(), risks=()):
        clamp=lambda x:max(0.0,min(1.0,float(x)))
        n,r,p,t,a=map(clamp,(novelty,evidence_strength,reproducibility,theoretical_relevance,algorithmic_relevance))
        return ImpactAssessment(
            discovery_id,n,r,p,clamp(.65*n+.35*t),clamp(.65*a+.35*n),
            clamp(.30*n+.30*r+.20*p+.20*(t+a)/2),tuple(risks),tuple(affected_fields),
            "Impact is separated into novelty, rigor, reproducibility, theoretical relevance and algorithmic relevance; it is not treated as a proof of real-world significance."
        )

    def directions(self, assessment:ImpactAssessment):
        base=assessment.scientific_impact
        return (
            ("formalize and generalize the result", .90*base, "extend assumptions or prove a stronger theorem","counterexample under a relaxed assumption","higher mathematical generality"),
            ("translate the mechanism into an algorithm", .85*assessment.algorithmic_impact, "implement a falsifiable algorithmic hypothesis","baseline wins under preregistered benchmark","new computational capability"),
            ("replicate across independent settings", .80*assessment.reproducibility, "reproduce with independent seeds/workers","failure to reproduce effect","stronger evidence"),
            ("map cross-domain consequences", .70*base, "test links to adjacent fields","no valid causal/mechanistic bridge","new research frontier"),
        )
