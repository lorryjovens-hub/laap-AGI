from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class ClaimStatus(str, Enum):
    DISCOVERED = "discovered"
    PROPOSED = "proposed"
    OPEN = "open"
    SUPPORTED = "supported"
    REFUTED = "refuted"
    DISPROVED = "disproved"
    RETRACTED = "retracted"
    SUPERSEDED = "superseded"

@dataclass(frozen=True)
class Claim:
    claim_id: str
    statement: str
    status: ClaimStatus = ClaimStatus.DISCOVERED
    formal_declaration_id: str | None = None
    source_ids: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)
