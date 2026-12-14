from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from enum import Enum
import json,sqlite3,uuid

class JobStatus(str,Enum):
    QUEUED="queued"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; DEAD_LETTER="dead_letter"

@dataclass(frozen=True)
class ResearchJob:
    job_id:str; idempotency_key:str; experiment_id:str; status:JobStatus; attempt:int; max_attempts:int; payload:dict

class ResearchJobQueue:
    def __init__(self,db:sqlite3.Connection): self.db=db
    def enqueue(self,experiment_id,payload,idempotency_key,max_attempts=3):
        existing=self.db.execute("SELECT * FROM mug_research_jobs WHERE idempotency_key=?",(idempotency_key,)).fetchone()
        if existing:return self._row(existing)
        job_id=f"job:{uuid.uuid4().hex}"
        self.db.execute("INSERT INTO mug_research_jobs (job_id,idempotency_key,experiment_id,status,attempt,max_attempts,payload_json) VALUES (?,?,?,?,?,?,?)",
            (job_id,idempotency_key,experiment_id,JobStatus.QUEUED.value,0,max_attempts,json.dumps(payload,sort_keys=True)))
        self.db.commit(); return self.get(job_id)
    def claim(self,worker_id,lease_seconds=300,job_id=None):
        now=datetime.now(timezone.utc)
        self.db.execute("UPDATE mug_research_jobs SET status=?,lease_owner=NULL,lease_expires_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE status=? AND attempt>=max_attempts AND lease_expires_at<?",
                        (JobStatus.DEAD_LETTER.value,JobStatus.RUNNING.value,now.isoformat()))
        self.db.commit()
        if job_id is not None:
            row=self.db.execute("SELECT * FROM mug_research_jobs WHERE job_id=? AND (status=? OR (status=? AND lease_expires_at<?))",
                (job_id,JobStatus.QUEUED.value,JobStatus.RUNNING.value,now.isoformat())).fetchone()
        else:
            row=self.db.execute("SELECT * FROM mug_research_jobs WHERE status=? OR (status=? AND lease_expires_at<?) ORDER BY CASE WHEN status=? THEN 0 ELSE 1 END,created_at",
                (JobStatus.QUEUED.value,JobStatus.RUNNING.value,now.isoformat(),JobStatus.RUNNING.value)).fetchone()
        if not row:return None
        attempt=int(row["attempt"])+1
        if attempt>int(row["max_attempts"]):
            self.db.execute("UPDATE mug_research_jobs SET status=?,lease_owner=NULL,lease_expires_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE job_id=?",(JobStatus.DEAD_LETTER.value,row["job_id"]))
            self.db.commit(); return self.get(row["job_id"]) if job_id is not None else self.claim(worker_id,lease_seconds)
        expires=now+timedelta(seconds=lease_seconds)
        self.db.execute("UPDATE mug_research_jobs SET status=?,attempt=?,lease_owner=?,lease_expires_at=?,updated_at=CURRENT_TIMESTAMP WHERE job_id=?",
            (JobStatus.RUNNING.value,attempt,worker_id,expires.isoformat(),row["job_id"]))
        self.db.commit(); return self.get(row["job_id"])

    def complete(self,job_id,result):
        self.db.execute("UPDATE mug_research_jobs SET status=?,result_json=?,lease_owner=NULL,lease_expires_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE job_id=?",(JobStatus.SUCCEEDED.value,json.dumps(result,sort_keys=True),job_id))
        self.db.commit(); return self.get(job_id)

    def fail(self,job_id,error):
        row=self.db.execute("SELECT * FROM mug_research_jobs WHERE job_id=?",(job_id,)).fetchone()
        if not row: raise KeyError(job_id)
        status=JobStatus.DEAD_LETTER.value if int(row["attempt"])>=int(row["max_attempts"]) else JobStatus.QUEUED.value
        self.db.execute("UPDATE mug_research_jobs SET status=?,error=?,lease_owner=NULL,lease_expires_at=NULL,updated_at=CURRENT_TIMESTAMP WHERE job_id=?",(status,error,job_id))
        self.db.commit(); return self.get(job_id)

    def get(self,job_id):
        row=self.db.execute("SELECT * FROM mug_research_jobs WHERE job_id=?",(job_id,)).fetchone()
        if not row: raise KeyError(job_id)
        return self._row(row)

    @staticmethod
    def _row(row):
        return ResearchJob(row["job_id"],row["idempotency_key"],row["experiment_id"],JobStatus(row["status"]),int(row["attempt"]),int(row["max_attempts"]),json.loads(row["payload_json"]))
