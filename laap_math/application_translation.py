from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum

class TranslationStage(StrEnum):
    DISCOVERY="discovery"; MECHANISM="mechanism"; ALGORITHM="algorithm"
    BENCHMARK="benchmark"; PROTOTYPE="prototype"; DEPLOYMENT="deployment"

@dataclass(frozen=True)
class MathematicalInsight:
    insight_id:str; title:str; theorem_or_conjecture:str; verified:bool
    mechanism:str; domains:tuple[str,...]

@dataclass(frozen=True)
class ApplicationCandidate:
    application_id:str; insight_id:str; target_system:str; algorithmic_change:str
    measurable_metric:str; stage:TranslationStage; expected_gain:float
    evidence_refs:tuple[str,...]=field(default_factory=tuple)

class ApplicationTranslationEngine:
    """Convert verified mathematics into falsifiable engineering experiments."""
    def __init__(self)->None:
        self.insights={}; self.candidates={}
    def register(self, insight:MathematicalInsight)->None:
        if not insight.insight_id or insight.insight_id in self.insights: raise ValueError("invalid or duplicate insight")
        self.insights[insight.insight_id]=insight
    def propose(self, application_id, insight_id, target_system, algorithmic_change, measurable_metric, expected_gain, evidence_refs=()):
        insight=self.insights.get(insight_id)
        if insight is None: raise KeyError("unknown mathematical insight")
        if not insight.verified: raise ValueError("only verified insights can enter application translation")
        if not 0.0<=expected_gain<=1.0: raise ValueError("expected_gain must be in [0,1]")
        c=ApplicationCandidate(application_id,insight_id,target_system,algorithmic_change,measurable_metric,TranslationStage.ALGORITHM,expected_gain,evidence_refs)
        self.candidates[application_id]=c; return c
    def promote(self, application_id, stage, evidence_refs):
        c=self.candidates[application_id]
        if stage in (TranslationStage.BENCHMARK,TranslationStage.PROTOTYPE,TranslationStage.DEPLOYMENT) and not evidence_refs:
            raise ValueError("promotion requires evidence")
        u=ApplicationCandidate(**{**c.__dict__,"stage":stage,"evidence_refs":evidence_refs or c.evidence_refs})
        self.candidates[application_id]=u; return u
