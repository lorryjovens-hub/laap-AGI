from __future__ import annotations
from dataclasses import dataclass,field
from typing import Any,Callable
from .models import Observation,ScientificCycle,DiscoveryState,ResearchQuestion
from .orchestrator import ScientificDiscoveryRuntime
@dataclass
class DiscoveryIntegration:
    runtime:ScientificDiscoveryRuntime=field(default_factory=ScientificDiscoveryRuntime)
    def ingest(self,life_id:str,signals:list[dict[str,Any]])->ScientificCycle:
        obs=[Observation(str(s["id"]),str(s.get("modality","unknown")),int(s.get("timestamp_ms",0)),str(s.get("content_ref","")),float(s.get("confidence",1.0)),dict(s.get("metadata",{}))) for s in signals]
        return self.runtime.start(life_id,obs)
    def run_question(self,cycle:ScientificCycle,statement:str,domains:list[str])->dict[str,Any]:
        q=self.runtime.formulate(cycle,statement,domains)
        tasks=self.runtime.plan_swarm(cycle,q)
        cycle.events.append({"type":"research.dispatch.ready","task_ids":[t.task_id for t in tasks]})
        cycle.state=DiscoveryState.EXECUTE
        return {"cycle_id":cycle.cycle_id,"question":q,"tasks":tasks,"state":cycle.state.value,"digest":cycle.digest()}
    def observe_result(self,cycle:ScientificCycle,evidence:dict[str,Any])->bool:
        accepted=bool(evidence.get("accepted",False)) and bool(evidence.get("evidence_id"))
        cycle.events.append({"type":"evidence.accepted" if accepted else "evidence.rejected","evidence_id":evidence.get("evidence_id")})
        cycle.state=DiscoveryState.SYNTHESIZE if accepted else DiscoveryState.VERIFY
        return accepted
