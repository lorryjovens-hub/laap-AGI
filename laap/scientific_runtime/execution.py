from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
from typing import Any,Protocol
import hashlib,json,time
class ExecutionKind(str,Enum): PROOF="proof"; SIMULATION="simulation"; BENCHMARK="benchmark"; EXPERIMENT="experiment"
@dataclass(frozen=True)
class ExecutionRequest:
    task_id:str
    kind:ExecutionKind
    payload:dict[str,Any]=field(default_factory=dict)
    max_runtime_seconds:int=300
    network_enabled:bool=False
@dataclass(frozen=True)
class ExecutionArtifact:
    artifact_id:str
    task_id:str
    kind:ExecutionKind
    status:str
    digest:str
    evidence:dict[str,Any]
class ScientificExecutor(Protocol):
    def execute(self,request:ExecutionRequest)->ExecutionArtifact: ...
class DeterministicExecutor:
    def execute(self,request:ExecutionRequest)->ExecutionArtifact:
        if request.network_enabled or request.max_runtime_seconds<=0: raise ValueError("unsafe execution policy")
        raw=json.dumps({"task_id":request.task_id,"kind":request.kind.value,"payload":request.payload},sort_keys=True,default=str).encode()
        digest=hashlib.sha256(raw).hexdigest()
        return ExecutionArtifact(f"artifact:{digest[:16]}",request.task_id,request.kind,"completed",digest,{"execution":"deterministic-boundary","network_enabled":False})
@dataclass
class ScientificExecutionFabric:
    executors:dict[ExecutionKind,ScientificExecutor]=field(default_factory=dict)
    def register(self,kind,executor): self.executors[kind]=executor
    def execute(self,request):
        executor=self.executors.get(request.kind)
        if executor is None: raise LookupError(f"no executor for {request.kind.value}")
        return executor.execute(request)
