from __future__ import annotations
from .models import ResearchQuestion,ExplorationPlan
class MultidisciplinaryPlanner:
    def plan(self,q:ResearchQuestion)->ExplorationPlan:
        roles={d.value:("formalize" if d.value=="mathematics" else "model" if d.value in {"physics","chemistry","biology","climate_science","astronomy"} else "analyze" if d.value in {"computer_science","cognitive_science","neuroscience","social_science","economics","linguistics","medicine"} else "design") for d in q.domains}
        stages=("problem_definition","literature_map","cross_domain_model","formal_or_computational_test","independent_validation","evidence_review","synthesis")
        evidence=("source_provenance","reproducible_artifact","independent_check","formal_proof_or_statistical_test")
        return ExplorationPlan("plan:"+q.question_id,q.question_id,stages,roles,evidence,estimated_compute=max(1.0,len(q.domains)*10.0))
