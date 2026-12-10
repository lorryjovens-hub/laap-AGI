"""Evidence links for the Mathematical Universe Graph (V1.8)."""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
import json

class EvidenceKind(StrEnum):
    SOURCE="source"; RAG="rag"; EXPERIMENT="experiment"; COUNTEREXAMPLE="counterexample"; LEAN_KERNEL="lean_kernel"; HUMAN_REVIEW="human_review"

class EvidenceTrust(StrEnum):
    CONTEXT="context"; SUPPORT="support"; VERIFIED="verified"

@dataclass(frozen=True)
class MUGEvidenceLink:
    link_id: str
    node_id: str
    evidence_id: str
    kind: EvidenceKind
    trust: EvidenceTrust
    content_hash: str
    source_id: str|None=None
    source_revision: str|None=None
    environment_hash: str|None=None
    verified: bool=False

    def __post_init__(self):
        if self.trust is EvidenceTrust.VERIFIED and not self.verified:
            raise ValueError("verified trust requires verified=True")
        if self.kind is EvidenceKind.LEAN_KERNEL and not self.verified:
            raise ValueError("Lean kernel evidence must be marked verified")

def evidence_digest(link: MUGEvidenceLink) -> str:
    payload={k:v.value if isinstance(v,StrEnum) else v for k,v in link.__dict__.items()}
    return sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
