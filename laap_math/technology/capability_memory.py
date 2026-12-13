from dataclasses import dataclass
from typing import Iterable
from .models import CapabilityDelta
@dataclass(frozen=True)
class CapabilitySnapshot:
 snapshot_id:str; system_id:str; metrics:dict[str,float]; evidence_refs:tuple[str,...]=()
class CapabilityMemory:
 def __init__(self): self.snapshots=[]
 def record(self,snapshot): self.snapshots.append(snapshot); return snapshot
 def latest(self,system_id):
  return next((s for s in reversed(self.snapshots) if s.system_id==system_id),None)
 def apply_delta(self,system_id,delta:CapabilityDelta,evidence_refs:Iterable[str]=()):
  previous=self.latest(system_id); metrics=dict(previous.metrics) if previous else {}; metrics[delta.metric]=delta.candidate_score
  refs=tuple(dict.fromkeys((previous.evidence_refs if previous else ())+tuple(evidence_refs)+delta.evidence_refs))
  return self.record(CapabilitySnapshot(f"cap:{system_id}:{len(self.snapshots)+1}",system_id,metrics,refs))
