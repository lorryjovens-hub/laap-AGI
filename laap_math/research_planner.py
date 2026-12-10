"""V1.9 bounded research planning and DAG compilation."""
from __future__ import annotations
from dataclasses import dataclass
from .research_lab import ResearchAgentRole,ResearchLab,ResearchTask

@dataclass(frozen=True)
class ResearchPlan:
    run_id: str
    objective: str
    task_ids: tuple[str,...]

class ResearchPlanner:
    """Compiles a research objective into an auditable, bounded agent DAG."""
    def build(self, lab: ResearchLab, run_id: str, objective: str) -> ResearchPlan:
        if not objective.strip(): raise ValueError("objective must not be empty")
        explorer=lab.add_task(run_id,ResearchAgentRole.EXPLORER,"Map definitions, known results and nearby concepts.",priority=100)
        literature=lab.add_task(run_id,ResearchAgentRole.LITERATURE,"Find relevant sources and provenance.",(explorer.task_id,),80)
        counter=lab.add_task(run_id,ResearchAgentRole.COUNTEREXAMPLE,"Search for counterexamples and boundary cases.",(explorer.task_id,),90)
        proof=lab.add_task(run_id,ResearchAgentRole.PROOF,"Search for proof strategies using formal context.",(explorer.task_id,counter.task_id),90)
        formal=lab.add_task(run_id,ResearchAgentRole.FORMALIZER,"Translate the strongest candidate into a formal proof target.",(proof.task_id,),70)
        critic=lab.add_task(run_id,ResearchAgentRole.CRITIC,"Challenge the candidate and inspect evidence gaps.",(literature.task_id,counter.task_id,formal.task_id),100)
        synth=lab.add_task(run_id,ResearchAgentRole.SYNTHESIZER,"Synthesize findings without promoting unverified claims.",(literature.task_id,counter.task_id,formal.task_id,critic.task_id),110)
        return ResearchPlan(run_id,objective,tuple(x.task_id for x in (explorer,literature,counter,proof,formal,critic,synth)))
