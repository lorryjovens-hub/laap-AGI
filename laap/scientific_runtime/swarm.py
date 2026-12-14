from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
class SpecialistRole(str,Enum): DIRECTOR="research_director"; MATHEMATICIAN="mathematician"; PHYSICIST="physicist"; CHEMIST="chemist"; BIOLOGIST="biologist"; CS="computer_scientist"; EXPERIMENT="experiment"; SIMULATION="simulation"; PROOF="proof"; COUNTEREXAMPLE="counterexample"; REVIEWER="reviewer"
@dataclass(frozen=True)
class SpecialistTask:
    task_id:str
    role:SpecialistRole
    objective:str
    dependencies:tuple[str,...]=()
    evidence_required:bool=True
@dataclass
class ScientificSwarm:
    def plan(self,domains:list[str],objective:str)->list[SpecialistTask]:
        role_map={"mathematics":SpecialistRole.MATHEMATICIAN,"physics":SpecialistRole.PHYSICIST,"chemistry":SpecialistRole.CHEMIST,"biology":SpecialistRole.BIOLOGIST,"computer_science":SpecialistRole.CS}
        tasks=[SpecialistTask("task:director",SpecialistRole.DIRECTOR,objective)]
        for i,d in enumerate(dict.fromkeys(domains)):
            tasks.append(SpecialistTask(f"task:{d}:{i}",role_map.get(d,SpecialistRole.DIRECTOR),objective,("task:director",)))
        tasks += [SpecialistTask("task:counterexample",SpecialistRole.COUNTEREXAMPLE,objective,tuple(t.task_id for t in tasks)),SpecialistTask("task:review",SpecialistRole.REVIEWER,objective,("task:counterexample",))]
        return tasks
