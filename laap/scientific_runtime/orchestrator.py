from __future__ import annotations
from dataclasses import dataclass,field
from .models import Observation,ResearchQuestion,ScientificCycle,DiscoveryState
from .temporal import TemporalFusion
from .swarm import ScientificSwarm
@dataclass
class ScientificDiscoveryRuntime:
    temporal:TemporalFusion=field(default_factory=TemporalFusion)
    swarm:ScientificSwarm=field(default_factory=ScientificSwarm)
    def start(self,life_id:str,observations:list[Observation])->ScientificCycle:
        cycle=ScientificCycle(f"cycle:{life_id}:{len(observations)}",life_id,observations=list(observations))
        aligned=self.temporal.align(observations)
        cycle.events.append({"type":"observation.aligned","groups":len(aligned)})
        cycle.state=DiscoveryState.QUESTION
        return cycle
    def formulate(self,cycle:ScientificCycle,statement:str,domains:list[str])->ResearchQuestion:
        q=ResearchQuestion(f"rq:{cycle.cycle_id}:0",statement,tuple(dict.fromkeys(domains)),tuple(o.observation_id for o in cycle.observations))
        cycle.questions.append(q); cycle.state=DiscoveryState.HYPOTHESIZE
        cycle.events.append({"type":"question.created","question_id":q.question_id})
        return q
    def plan_swarm(self,cycle:ScientificCycle,q:ResearchQuestion):
        tasks=self.swarm.plan(list(q.domains),q.statement); cycle.state=DiscoveryState.PLAN
        cycle.events.append({"type":"swarm.planned","tasks":len(tasks)})
        return tasks
