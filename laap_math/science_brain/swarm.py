from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
import uuid

class ResearchAgentRole(StrEnum):
    DIRECTOR="research_director"; CONJECTURE="conjecture_agent"; PROOF="proof_agent"
    COUNTEREXAMPLE="counterexample_agent"; EXPERIMENT="experiment_agent"; REVIEWER="review_agent"

@dataclass(frozen=True)
class SwarmTask:
    task_id:str; role:ResearchAgentRole; objective:str; dependencies:tuple[str,...]=(); status:str="queued"

class ResearchSwarmCoordinator:
    """Human-governed research swarm planner; execution remains behind worker/evidence gates."""
    def plan(self,hypothesis:dict):
        hid=hypothesis["hypothesis_id"]
        return [
            SwarmTask(f"task:{uuid.uuid4().hex}",ResearchAgentRole.CONJECTURE,"formalize assumptions",(hid,)),
            SwarmTask(f"task:{uuid.uuid4().hex}",ResearchAgentRole.COUNTEREXAMPLE,"search for falsifying cases",(hid,)),
            SwarmTask(f"task:{uuid.uuid4().hex}",ResearchAgentRole.PROOF,"attempt formal proof",(hid,)),
            SwarmTask(f"task:{uuid.uuid4().hex}",ResearchAgentRole.EXPERIMENT,"design reproducible benchmark",(hid,)),
            SwarmTask(f"task:{uuid.uuid4().hex}",ResearchAgentRole.REVIEWER,"independently review evidence",(hid,))
        ]
