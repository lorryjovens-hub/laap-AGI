from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import hashlib, json, uuid
from typing import Any, Callable

@dataclass(frozen=True)
class ResearchEnvelope:
    event_id:str
    life_id:str
    event_type:str
    source:str
    payload:dict[str,Any]
    correlation_id:str
    timestamp:str=field(default_factory=lambda:datetime.now(timezone.utc).isoformat())
    def digest(self)->str:
        body=asdict(self)
        return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()

class ResearchEventBus:
    """Small deterministic in-process bus; production transports can implement the same contract."""
    def __init__(self):
        self._handlers:dict[str,list[Callable[[ResearchEnvelope],None]]]={}
    def subscribe(self,event_type:str,handler:Callable[[ResearchEnvelope],None])->None:
        self._handlers.setdefault(event_type,[]).append(handler)
    def publish(self,envelope:ResearchEnvelope)->str:
        for handler in tuple(self._handlers.get(envelope.event_type,())):
            handler(envelope)
        for handler in tuple(self._handlers.get("*",())):
            handler(envelope)
        return envelope.digest()
    def envelope(self,life_id:str,event_type:str,source:str,payload:dict,correlation_id:str|None=None)->ResearchEnvelope:
        return ResearchEnvelope(uuid.uuid4().hex,life_id,event_type,source,payload,correlation_id or uuid.uuid4().hex)
