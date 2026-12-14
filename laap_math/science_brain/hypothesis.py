from __future__ import annotations
from dataclasses import dataclass, field
import hashlib

@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id:str; statement:str; rationale:str; source_memory_ids:tuple[str,...]
    priority:float; falsifier:str; required_evidence:tuple[str,...]=()
    status:str="proposed"; metadata:dict=field(default_factory=dict)

class HypothesisEngine:
    """Generates falsifiable research hypotheses from memory and structural gaps."""
    def generate(self, problem_id, observations, gaps, memory_ids=()):
        results=[]
        for i,gap in enumerate(gaps):
            statement=f"{gap} may explain an observable property of {problem_id}."
            rationale=f"Observation cluster: {', '.join(observations[:3]) or 'none'}; structural gap: {gap}."
            digest=hashlib.sha256(statement.encode()).hexdigest()[:16]
            results.append(Hypothesis(f"hyp:{digest}",statement,rationale,tuple(memory_ids),
                max(0.0,min(1.0,.5+.1*len(observations))),f"Find a counterexample to: {statement}",
                ("independent_experiment","counterexample_search")))
        return results
