import pytest

from laap_math.arena import Contribution, ContributionKind, GlobalResearchArena, ResearchParticipant, ParticipantKind, ResearchProblem
from laap_math.arena.verification import ArenaVerificationService
from laap_math.evidence_kernel import Evidence, EvidenceKind, EvidenceTrust


def make_arena():
    arena = GlobalResearchArena()
    arena.register_participant(ResearchParticipant("agent-1", "Agent", ParticipantKind.AGENT))
    arena.publish_problem(ResearchProblem("p1", "P", "prove P", "logic"))
    arena.submit(Contribution("c1", "p1", "agent-1", ContributionKind.PROOF, "content"))
    return arena


def test_arena_cannot_promote_with_unverified_evidence():
    arena = make_arena()
    evidence = Evidence("e1", "c1", EvidenceKind.HUMAN_REVIEW, EvidenceTrust.SUPPORT, "h")
    with pytest.raises(ValueError):
        ArenaVerificationService(arena).verify_with_evidence("c1", evidence)


def test_arena_promotion_requires_verified_evidence():
    arena = make_arena()
    evidence = Evidence("e2", "c1", EvidenceKind.LEAN_KERNEL, EvidenceTrust.VERIFIED, "h", environment_hash="env", verified=True, verifier="lean")
    result = ArenaVerificationService(arena).verify_with_evidence("c1", evidence, score=1.0)
    assert result.evidence_id == "e2"
    assert arena.contributions["c1"].verification_ref == "e2"
    assert arena.contributions["c1"].status.value == "verified"
