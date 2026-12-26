from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

class VerificationStatus(StrEnum):
    UNCHECKED="UNCHECKED"; CHECKED="CHECKED"; KERNEL_VERIFIED="KERNEL_VERIFIED"; FAILED="FAILED"; UNSUPPORTED="UNSUPPORTED"
@dataclass(frozen=True)
class VerificationResult:
    status: VerificationStatus
    checker: str
    message: str
    evidence: dict[str,Any]=field(default_factory=dict)
