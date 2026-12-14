from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
from typing import Any
import time
class WorkerStatus(str,Enum): QUEUED="queued"; LEASED="leased"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"
@dataclass
class WorkerLease:
    job_id:str
    worker_id:str
    expires_at:float
@dataclass
class ScientificScheduler:
    leases:dict[str,WorkerLease]=field(default_factory=dict)
    def lease(self,job_id,worker_id,ttl_seconds=300):
        if job_id in self.leases: raise ValueError("job already leased")
        lease=WorkerLease(job_id,worker_id,time.time()+ttl_seconds); self.leases[job_id]=lease; return lease
    def release(self,job_id): self.leases.pop(job_id,None)
