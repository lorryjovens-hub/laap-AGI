from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
from datetime import datetime
import hashlib, json, os, tempfile
from .runtime import ResearchRun, ResearchStep
from .state import RunStatus

class CheckpointStore:
    """Append-only, hash-chained checkpoints for crash recovery and audit."""
    def __init__(self, root:str|Path=".laap/checkpoints"):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
    def _path(self,run_id:str)->Path: return self.root/f"{run_id}.jsonl"
    def save(self,run:ResearchRun)->str:
        payload={"run_id":run.run_id,"problem_id":run.problem_id,"objective":run.objective,
                 "status":run.status.value,"steps":[asdict(s) for s in run.steps],
                 "started_at":run.started_at.isoformat(),
                 "finished_at":run.finished_at.isoformat() if run.finished_at else None}
        raw=json.dumps(payload,sort_keys=True,separators=(",",":"))
        p=self._path(run.run_id); prev=""
        if p.exists():
            lines=[x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
            if lines: prev=json.loads(lines[-1])["hash"]
        digest=hashlib.sha256((prev+raw).encode()).hexdigest()
        record={"seq":len(run.steps),"prev_hash":prev,"hash":digest,"payload":payload}
        fd,tmp=tempfile.mkstemp(dir=self.root,prefix=f".{run.run_id}.",text=True); os.close(fd)
        try:
            Path(tmp).write_text(json.dumps(record,sort_keys=True)+"\n",encoding="utf-8")
            with open(tmp,"r",encoding="utf-8") as f: os.fsync(f.fileno())
            with open(p,"a",encoding="utf-8") as out:
                out.write(Path(tmp).read_text(encoding="utf-8")); out.flush(); os.fsync(out.fileno())
        finally: Path(tmp).unlink(missing_ok=True)
        return digest
    def load(self,run_id:str)->ResearchRun|None:
        p=self._path(run_id)
        if not p.exists(): return None
        lines=[x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if not lines: return None
        payload=json.loads(lines[-1])["payload"]
        run=ResearchRun(run_id,payload["problem_id"],payload["objective"],RunStatus(payload["status"]))
        run.started_at=datetime.fromisoformat(payload["started_at"])
        run.finished_at=datetime.fromisoformat(payload["finished_at"]) if payload["finished_at"] else None
        run.steps=[ResearchStep(**s) for s in payload["steps"]]
        return run
