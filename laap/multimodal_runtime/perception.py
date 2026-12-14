from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import hashlib, json, time

class PerceptionModality(str, Enum):
    TEXT="text"; AUDIO="audio"; VISION="vision"; SCREEN="screen"; SENSOR="sensor"; DEVICE="device"

@dataclass(frozen=True)
class PerceptionFrame:
    modality: PerceptionModality
    content: Any
    timestamp: float = field(default_factory=time.time)
    source: str = "environment"
    confidence: float = 1.0
    metadata: dict[str,Any] = field(default_factory=dict)

@dataclass(frozen=True)
class FusedObservation:
    observation_id: str
    frames: tuple[PerceptionFrame,...]
    entities: tuple[dict[str,Any],...]
    relations: tuple[dict[str,Any],...]
    uncertainty: float
    digest: str

class MultimodalPerception:
    def fuse(self, frames:list[PerceptionFrame]) -> FusedObservation:
        ordered=tuple(sorted(frames,key=lambda x:x.timestamp))
        entities=[]; relations=[]
        for f in ordered:
            if isinstance(f.content,dict):
                entities.extend(f.content.get("entities",[])); relations.extend(f.content.get("relations",[]))
        payload={"frames":[{"m":f.modality.value,"c":f.content,"t":f.timestamp,"s":f.source} for f in ordered],"entities":entities,"relations":relations}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,default=str).encode()).hexdigest()
        return FusedObservation("obs:"+digest[:24],ordered,tuple(entities),tuple(relations),
                                max(0.0,1.0-(sum(f.confidence for f in ordered)/max(1,len(ordered)))),digest)
