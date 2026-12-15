"""Bridge V1.9 lab findings into trace/evidence/MUG boundaries."""
from __future__ import annotations
from .research_trace import ResearchTrace
from .mug_evidence import MUGEvidenceLink

class ResearchLabBridge:
    def __init__(self,trace:ResearchTrace,world):
        self.trace=trace; self.world=world
    def record_task(self,task):
        return self.trace.emit(task.run_id,"research_task",{"task_id":task.task_id,"role":task.role.value,"objective":task.objective,"state":task.state.value})
    def record_finding(self,finding):
        return self.trace.emit(finding.task_id,"agent_finding",{"finding_id":finding.finding_id,"kind":finding.kind,"summary":finding.summary,"evidence_ids":list(finding.evidence_ids),"confidence":finding.confidence})
    def attach_evidence(self,link:MUGEvidenceLink):
        self.world.add_evidence(link)
