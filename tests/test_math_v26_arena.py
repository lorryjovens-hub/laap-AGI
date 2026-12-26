from laap_math.arena import *
from laap_math.arena.leaderboard import Leaderboard

def test_problem_and_verified_contribution():
    a=GlobalResearchArena()
    a.register_participant(ResearchParticipant("u1","Researcher",ParticipantKind.HUMAN,"CN"))
    a.publish_problem(ResearchProblem("p1","Open conjecture","prove X","number_theory"))
    a.activate("p1")
    a.submit(Contribution("c1","p1","u1",ContributionKind.LEMMA,"hash"))
    a.verify_contribution("c1","lean://proof/1",3.0)
    assert a.contributions["c1"].status is ContributionStatus.VERIFIED
    assert Leaderboard().from_arena(a)[0].participant_id=="u1"

def test_live_sequence():
    f=LiveResearchFeed()
    f.publish(LiveEvent("e1","p1","a1",1,"started",{}))
    f.publish(LiveEvent("e2","p1","a1",2,"proof",{}))
    assert len(f.tail("p1"))==2

def test_sponsorship_lifecycle():
    l=SponsorshipLedger()
    l.pledge(Sponsorship("s1","p1","u1",1000))
    l.transition("s1",SponsorshipStatus.FUNDED)
    l.transition("s1",SponsorshipStatus.RELEASED)

def test_award_requires_evidence():
    r=AwardRegistry()
    r.nominate(Award("a1","Frontier Award",2026,("u1",),("e1",)))
    assert "a1" in r.awards
