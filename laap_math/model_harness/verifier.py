from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

class VerificationStatus(str,Enum):
    NOT_VERIFIED="not_verified"
    VERIFIED="verified"
    FAILED="failed"

@dataclass(frozen=True)
class VerificationResult:
    status: VerificationStatus
    diagnostics: tuple[str,...]=()
    evidence_id: str|None=None

class Verifier(Protocol):
    async def verify(self, *, source: str, formal_system: str) -> VerificationResult: ...
