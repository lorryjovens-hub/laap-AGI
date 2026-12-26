"""Verification-aware Arena adapter.

Arena scoring is a network concern; mathematical truth remains governed by the
Evidence Kernel. This adapter prevents a caller from promoting a contribution
using an arbitrary verification reference.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..evidence_kernel import Evidence, EvidenceTrust, EvidenceKind
from ..events import EventService, EventType
from .arena import GlobalResearchArena


@dataclass(frozen=True)
class VerifiedContributionResult:
    contribution_id: str
    evidence_id: str
    event_id: str


class ArenaVerificationService:
    def __init__(self, arena: GlobalResearchArena, events: EventService | None = None) -> None:
        self.arena = arena
        self.events = events

    def verify_with_evidence(
        self,
        contribution_id: str,
        evidence: Evidence,
        *,
        score: float = 0.0,
        sequence: int = 1,
    ) -> VerifiedContributionResult:
        contribution = self.arena.contributions.get(contribution_id)
        if contribution is None:
            raise KeyError(contribution_id)
        if evidence.subject_id != contribution_id:
            raise ValueError("evidence subject_id must match contribution")
        if evidence.trust is not EvidenceTrust.VERIFIED or not evidence.verified:
            raise ValueError("only verified evidence can verify an arena contribution")
        if evidence.kind is EvidenceKind.LEAN_KERNEL and not evidence.environment_hash:
            raise ValueError("Lean verification evidence requires environment_hash")

        updated = self.arena.verify_contribution(
            contribution_id,
            evidence.evidence_id,
            score,
        )
        event_id = ""
        if self.events is not None:
            event = self.events.emit(
                EventType.CONTRIBUTION_VERIFIED,
                contribution_id,
                {
                    "problem_id": updated.problem_id,
                    "author_id": updated.author_id,
                    "evidence_id": evidence.evidence_id,
                    "evidence_kind": evidence.kind.value,
                    "score": updated.score,
                },
                sequence,
            )
            event_id = event.event_id
        return VerifiedContributionResult(contribution_id, evidence.evidence_id, event_id)
