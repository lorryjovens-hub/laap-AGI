from __future__ import annotations
from dataclasses import dataclass
from .models import Observation
@dataclass(frozen=True)
class AlignedObservation:
    timestamp_ms:int
    observations:tuple[Observation,...]
    confidence:float
class TemporalFusion:
    def __init__(self,tolerance_ms:int=120): self.tolerance_ms=tolerance_ms
    def align(self,observations:list[Observation])->list[AlignedObservation]:
        groups:list[list[Observation]]=[]
        for obs in sorted(observations,key=lambda x:x.timestamp_ms):
            if not groups or obs.timestamp_ms-groups[-1][-1].timestamp_ms>self.tolerance_ms: groups.append([obs])
            else: groups[-1].append(obs)
        return [AlignedObservation(sum(o.timestamp_ms for o in g)//len(g),tuple(g),sum(o.confidence for o in g)/len(g)) for g in groups]
