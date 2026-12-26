from __future__ import annotations
import hashlib, json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from .events import ResearchEventStore

@dataclass(frozen=True)
class ReplaySnapshot:
    run_id:str
    event_count:int
    event_types:tuple[str,...]
    payloads:tuple[dict[str,Any],...]

class CheckpointReplay:
    def __init__(self, root:str|Path): self.root=Path(root)
    def verify_chain(self, run_id:str)->bool:
        p=self.root/f"{run_id}.jsonl"
        if not p.exists(): return False
        prev=""
        try:
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip(): continue
                record=json.loads(line)
                payload=json.dumps(record["payload"],sort_keys=True,separators=(",",":"))
                expected=hashlib.sha256((prev+payload).encode()).hexdigest()
                if record.get("prev_hash","")!=prev or record.get("hash")!=expected: return False
                prev=record["hash"]
            return True
        except (OSError,KeyError,TypeError,ValueError,json.JSONDecodeError):
            return False

class ResearchReplay:
    def __init__(self,events:ResearchEventStore): self.events=events
    def snapshot(self,run_id:str)->ReplaySnapshot:
        events=self.events.list(run_id)
        return ReplaySnapshot(run_id,len(events),tuple(e.event_type for e in events),tuple(e.payload for e in events))
