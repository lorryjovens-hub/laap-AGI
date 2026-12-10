from laap_math.arena import *

def test_participant_registration():
    a=GlobalResearchArena()
    a.register_participant(ResearchParticipant("u1","Researcher",ParticipantKind.HUMAN,"CN"))
    assert "u1" in a.participants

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
