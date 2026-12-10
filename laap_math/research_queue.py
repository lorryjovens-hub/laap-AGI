from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Protocol

def _now(): return datetime.now(timezone.utc)

class QueueState(str, Enum):
    QUEUED="queued"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; CANCELLED="cancelled"

@dataclass
class QueueItem:
    job_id: str
    available_at: datetime
    attempts: int = 0
    max_attempts: int = 3
    state: QueueState = QueueState.QUEUED
    leased_by: str | None = None
    lease_until: datetime | None = None
    idempotency_key: str | None = None
    last_error: str | None = None

class ResearchQueue(Protocol):
    def enqueue(self, item: QueueItem) -> None: ...
    def claim(self, worker_id: str, lease_seconds: int = 300) -> QueueItem | None: ...
    def ack(self, job_id: str) -> None: ...
    def fail(self, job_id: str, error: str, retry_delay_seconds: int = 0) -> None: ...
    def recover_expired(self) -> int: ...

class MemoryResearchQueue:
    def __init__(self): self.items={}
    def enqueue(self, item): self.items.setdefault(item.job_id, item)
    def claim(self, worker_id, lease_seconds=300):
        self.recover_expired(); now=_now()
        c=[x for x in self.items.values() if x.state==QueueState.QUEUED and x.available_at<=now]
        if not c: return None
        item=sorted(c,key=lambda x:(x.available_at,x.job_id))[0]
        item.state=QueueState.RUNNING; item.attempts+=1; item.leased_by=worker_id
        item.lease_until=now+timedelta(seconds=lease_seconds); return item
    def ack(self, job_id):
        item=self.items[job_id]; item.state=QueueState.SUCCEEDED; item.leased_by=None; item.lease_until=None
    def fail(self, job_id, error, retry_delay_seconds=0):
        item=self.items[job_id]; item.last_error=error; item.leased_by=None; item.lease_until=None
        if item.attempts < item.max_attempts:
            item.state=QueueState.QUEUED; item.available_at=_now()+timedelta(seconds=retry_delay_seconds)
        else: item.state=QueueState.FAILED
    def recover_expired(self):
        now=_now(); n=0
        for item in self.items.values():
            if item.state==QueueState.RUNNING and item.lease_until and item.lease_until<=now:
                item.state=QueueState.QUEUED; item.leased_by=None; item.lease_until=None; n+=1
        return n

@dataclass(frozen=True)
class WorkerResult:
    job_id: str
    state: QueueState
    attempts: int
    error: str | None = None

class ResearchWorker:
    def __init__(self, queue, worker_id, executor, lease_seconds=300):
        if not worker_id.strip(): raise ValueError("worker_id must not be empty")
        self.queue=queue; self.worker_id=worker_id; self.executor=executor; self.lease_seconds=lease_seconds
    def run_once(self):
        item=self.queue.claim(self.worker_id,self.lease_seconds)
        if item is None: return None
        try: self.executor(item.job_id)
        except Exception as exc:
            delay=min(300,2**max(0,item.attempts-1)); self.queue.fail(item.job_id,str(exc),delay)
            state=QueueState.FAILED if item.attempts>=item.max_attempts else QueueState.QUEUED
            return WorkerResult(item.job_id,state,item.attempts,str(exc))
        self.queue.ack(item.job_id); return WorkerResult(item.job_id,QueueState.SUCCEEDED,item.attempts)
    def drain(self,max_jobs=1):
        out=[]
        for _ in range(max_jobs):
            x=self.run_once()
            if x is None: break
            out.append(x)
        return out


class PostgresResearchQueue:
    """Production queue adapter. Requires psycopg and the V1.6 schema."""
    def __init__(self, connection_factory):
        self.connection_factory = connection_factory

    def enqueue(self, item):
        with self.connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO math_research_queue
                       (job_id, available_at, attempts, max_attempts, state, idempotency_key)
                       VALUES (%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (job_id) DO NOTHING""",
                    (item.job_id, item.available_at, item.attempts, item.max_attempts,
                     item.state.value, item.idempotency_key),
                )
            conn.commit()

    def claim(self, worker_id, lease_seconds=300):
        with self.connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """WITH candidate AS (
                         SELECT job_id FROM math_research_queue
                         WHERE state='queued' AND available_at <= now()
                         ORDER BY available_at, job_id
                         FOR UPDATE SKIP LOCKED LIMIT 1
                       )
                       UPDATE math_research_queue q
                       SET state='running', attempts=q.attempts+1,
                           leased_by=%s, lease_until=now() + (%s * interval '1 second')
                       FROM candidate c WHERE q.job_id=c.job_id
                       RETURNING q.job_id,q.available_at,q.attempts,q.max_attempts,q.state,
                                 q.leased_by,q.lease_until,q.idempotency_key,q.last_error""",
                    (worker_id, lease_seconds),
                )
                row = cur.fetchone()
            conn.commit()
        if row is None:
            return None
        return QueueItem(row[0], row[1], row[2], row[3], QueueState(row[4]), row[5], row[6], row[7], row[8])

    def ack(self, job_id):
        with self.connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE math_research_queue SET state='succeeded',leased_by=NULL,lease_until=NULL WHERE job_id=%s", (job_id,))
            conn.commit()

    def fail(self, job_id, error, retry_delay_seconds=0):
        with self.connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """UPDATE math_research_queue
                       SET state=CASE WHEN attempts < max_attempts THEN 'queued' ELSE 'failed' END,
                           available_at=CASE WHEN attempts < max_attempts
                               THEN now() + (%s * interval '1 second') ELSE available_at END,
                           leased_by=NULL, lease_until=NULL, last_error=%s
                       WHERE job_id=%s""",
                    (retry_delay_seconds, error, job_id),
                )
            conn.commit()

    def recover_expired(self):
        with self.connection_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE math_research_queue SET state='queued',leased_by=NULL,lease_until=NULL "
                    "WHERE state='running' AND lease_until <= now()"
                )
                count = cur.rowcount
            conn.commit()
        return count
