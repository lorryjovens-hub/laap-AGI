from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from pathlib import Path
import hashlib,json

from .events import ResearchEventStore

@dataclass(frozen=True)
class ReplaySnapshot:
    run_id:str
    event_count:int
    event_types:tuple[str,...]
    payloads:tuple[dict[str,Any],...]

class ResearchReplay:
    def __init__(self,events:ResearchEventStore): self.events=events
    def snapshot(self,run_id:str)->ReplaySnapshot:
        events=self.events.list(run_id)
        return ReplaySnapshot(run_id,len(events),tuple(e.event_type for e in events),tuple(e.payload for e in events))

class CheckpointReplay:
    """Compatibility facade supporting both event-store and checkpoint-path callers."""
    def __init__(self, source):
        self.source=source
        self._replay=ResearchReplay(source) if hasattr(source,"list") else None
    def replay(self,run_id:str)->ReplaySnapshot:
        if self._replay is None: raise TypeError("replay() requires an event store")
        return self._replay.snapshot(run_id)
    def verify_chain(self,run_id:str)->bool:
        root=Path(self.source)
        path=root/f"{run_id}.jsonl"
        if not path.exists(): return False
        previous=""
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            record=json.loads(line)
            payload=json.dumps(record["payload"],sort_keys=True,separators=(",",":"))
            expected=hashlib.sha256((previous+payload).encode()).hexdigest()
            if record.get("prev_hash","") != previous or record.get("hash") != expected:
                return False
            previous=record["hash"]
        return True
