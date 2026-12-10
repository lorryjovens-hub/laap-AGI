from __future__ import annotations
from collections.abc import Awaitable, Callable
from .models import VerificationResult, VerificationStatus

Checker = Callable[[str], Awaitable[VerificationResult]]
class VerificationGateway:
    def __init__(self, checkers: dict[str, Checker] | None = None): self.checkers=checkers or {}
    async def verify(self, language: str, artifact: str) -> VerificationResult:
        checker=self.checkers.get(language)
        if checker is None: return VerificationResult(VerificationStatus.UNSUPPORTED, language, "no trusted checker configured")
        result=await checker(artifact)
        if result.status == VerificationStatus.KERNEL_VERIFIED and language != "lean":
            raise ValueError("KERNEL_VERIFIED is reserved for a trusted kernel-backed checker")
        return result
