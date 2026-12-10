"""Append-only, hash-chained research trace for V1.8."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any

def _now(): return datetime.now(timezone.utc).isoformat()

@dataclass(frozen=True)
class ResearchTraceEvent:
    run_id: str
    sequence: int
    event_type: str
    payload: dict[str,Any]=field(default_factory=dict)
    occurred_at: str=field(default_factory=_now)
    previous_hash: str=""
    event_hash: str=""

    @staticmethod
    def build(run_id, sequence, event_type, payload, previous_hash=""):
        canonical={"run_id":run_id,"sequence":sequence,"event_type":event_type,"payload":payload,"previous_hash":previous_hash}
        digest=sha256(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        return ResearchTraceEvent(run_id,sequence,event_type,payload,_now(),previous_hash,digest)

class ResearchTrace:
    """In-memory reference implementation; production persistence is append-only SQL."""
    def __init__(self): self._events={}
    def append(self, event):
        bucket=self._events.setdefault(event.run_id,[])
        if bucket and event.sequence != bucket[-1].sequence+1: raise ValueError("trace sequence must be monotonic")
        if not bucket and event.sequence != 1: raise ValueError("first trace sequence must be 1")
        expected=ResearchTraceEvent.build(event.run_id,event.sequence,event.event_type,event.payload,event.previous_hash)
        if event.previous_hash != (bucket[-1].event_hash if bucket else ""): raise ValueError("trace previous_hash mismatch")
        if event.event_hash != expected.event_hash: raise ValueError("trace event_hash mismatch")
        bucket.append(event)
    def emit(self,run_id,event_type,payload):
        bucket=self._events.setdefault(run_id,[])
        previous=bucket[-1].event_hash if bucket else ""
        event=ResearchTraceEvent.build(run_id,len(bucket)+1,event_type,payload,previous)
        bucket.append(event); return event
    def list(self,run_id): return tuple(self._events.get(run_id,()))
