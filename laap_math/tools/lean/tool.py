from __future__ import annotations
from ..base import ToolContext, ToolResult
from ...verification.lean.worker import LeanWorker

class LeanVerificationTool:
    name="lean_verify"; permission="formal:verify"
    def __init__(self,worker:LeanWorker|None=None): self.worker=worker or LeanWorker()
    async def execute(self,arguments:dict,context:ToolContext)->ToolResult:
        artifact=str(arguments.get("artifact",""))
        result=await self.worker.verify(artifact)
        return ToolResult(self.name,result.status.value=="KERNEL_VERIFIED",
                          result.message,result.evidence,result.evidence)
