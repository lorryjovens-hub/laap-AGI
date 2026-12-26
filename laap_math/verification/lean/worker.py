from __future__ import annotations
from .sandbox import LeanSandbox
from ..models import VerificationResult

class LeanWorker:
    """Trusted verification facade; actual execution is delegated to the isolated sandbox."""
    def __init__(self, sandbox:LeanSandbox|None=None): self.sandbox=sandbox or LeanSandbox()
    async def verify(self, artifact:str)->VerificationResult:
        return await self.sandbox.verify(artifact)
