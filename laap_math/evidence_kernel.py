"""Canonical Evidence Kernel.

This package is intentionally stricter than the historical MUGEvidenceLink model.
It defines a common evidence vocabulary while keeping legacy MUG evidence compatible
through adapters.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
import json
from typing import Any


class EvidenceKind(StrEnum):
    SOURCE = "source"
    RAG = "rag"
    EXPERIMENT = "experiment"
    COUNTEREXAMPLE = "counterexample"
    LEAN_KERNEL = "lean_kernel"
    HUMAN_REVIEW = "human_review"
    MODEL_OUTPUT = "model_output"


class EvidenceTrust(StrEnum):
    CONTEXT = "context"
    SUPPORT = "support"
    VERIFIED = "verified"


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    subject_id: str
    kind: EvidenceKind
    trust: EvidenceTrust
    content_hash: str
    source_id: str | None = None
    source_revision: str | None = None
    environment_hash: str | None = None
    verifier: str | None = None
    verified: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.trust is EvidenceTrust.VERIFIED and not self.verified:
            raise ValueError("verified trust requires verified=True")
        if self.kind is EvidenceKind.LEAN_KERNEL:
            if not self.verified or self.trust is not EvidenceTrust.VERIFIED:
                raise ValueError("Lean kernel evidence must be verified")
            if not self.environment_hash:
                raise ValueError("Lean kernel evidence requires environment_hash")
            if not self.verifier:
                raise ValueError("Lean kernel evidence requires verifier")


def evidence_digest(evidence: Evidence) -> str:
    payload = {
        "evidence_id": evidence.evidence_id,
        "subject_id": evidence.subject_id,
        "kind": evidence.kind.value,
        "trust": evidence.trust.value,
        "content_hash": evidence.content_hash,
        "source_id": evidence.source_id,
        "source_revision": evidence.source_revision,
        "environment_hash": evidence.environment_hash,
        "verifier": evidence.verifier,
        "verified": evidence.verified,
        "metadata": evidence.metadata,
    }
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def legacy_mug_evidence(link: Any) -> Evidence:
    """Translate V1.8 MUGEvidenceLink without weakening its trust semantics."""
    kind = EvidenceKind(link.kind.value)
    trust = EvidenceTrust(link.trust.value)
    return Evidence(
        evidence_id=link.evidence_id,
        subject_id=link.node_id,
        kind=kind,
        trust=trust,
        content_hash=link.content_hash,
        source_id=link.source_id,
        source_revision=link.source_revision,
        environment_hash=link.environment_hash,
        verified=link.verified,
        verifier="legacy:mug_evidence" if link.verified else None,
    )
