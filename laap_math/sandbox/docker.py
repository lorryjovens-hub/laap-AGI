from __future__ import annotations
from dataclasses import dataclass
import asyncio, os, tempfile, time
from pathlib import Path
from typing import Sequence

@dataclass(frozen=True)
class SandboxResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    elapsed_seconds: float
    timed_out: bool=False

class DockerSandbox:
    """Bounded execution boundary for untrusted research workloads."""
    def __init__(self,image:str|None=None,timeout_seconds:float=30.0,memory:str="1g",
                 cpus:str="1.0",pids_limit:int=128):
        self.image=image or os.getenv("LAAP_SANDBOX_IMAGE","python:3.12-slim")
        self.timeout=timeout_seconds; self.memory=memory; self.cpus=cpus; self.pids_limit=pids_limit

    async def run(self,command:Sequence[str],files:dict[str,str]|None=None)->SandboxResult:
        if not command: raise ValueError("sandbox command cannot be empty")
        with tempfile.TemporaryDirectory(prefix="laap-sbx-") as td:
            root=Path(td); os.chmod(root,0o777)
            for rel,content in (files or {}).items():
                p=(root/rel).resolve()
                if root not in p.parents: raise ValueError("sandbox file escapes workspace")
                p.parent.mkdir(parents=True,exist_ok=True); os.chmod(p.parent,0o777)
                p.write_text(content,encoding="utf-8"); os.chmod(p,0o666)
            args=["docker","run","--rm","--network=none","--read-only",
                  "--tmpfs","/tmp:rw,nosuid,nodev,noexec,size=256m",
                  "--cap-drop=ALL","--security-opt=no-new-privileges",
                  "--pids-limit",str(self.pids_limit),"--memory",self.memory,"--cpus",self.cpus,
                  "--user","1000:1000","-v",f"{root}:/workspace:rw","-w","/workspace",self.image,*command]
            started=time.monotonic()
            try:
                proc=await asyncio.create_subprocess_exec(*args,stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,env={"PATH":"/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"})
                try: out,err=await asyncio.wait_for(proc.communicate(),timeout=self.timeout)
                except asyncio.TimeoutError:
                    proc.kill(); await proc.wait()
                    return SandboxResult(False,-1,"","timeout",time.monotonic()-started,True)
            except FileNotFoundError:
                return SandboxResult(False,-1,"","docker executable not found",time.monotonic()-started)
            return SandboxResult(proc.returncode==0,proc.returncode or 0,out.decode(errors="replace"),
                                 err.decode(errors="replace"),time.monotonic()-started)
