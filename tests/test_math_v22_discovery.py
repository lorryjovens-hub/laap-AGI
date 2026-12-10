import pytest
from laap_math.discovery_engine import CandidateGenerator, CandidateState, DiscoveryEngineV22, DiscoverySignal, DiscoveryStrategy, KnowledgeGap

def test_generation_is_deterministic():
    g=KnowledgeGap("g1","unproved","P","P is unproved",("src1",))
    s=DiscoverySignal("s1",DiscoveryStrategy.UNPROVED_CLAIM,("g1",),"u",.9,{"statement":"P holds for all n","novelty":.8,"provenance":["src1"]})
    gen=CandidateGenerator("rev-1")
    assert gen.generate([g],[s])==gen.generate([g],[s])

def test_lifecycle_is_explicit():
    g=KnowledgeGap("g1","gap","P","gap")
    s=DiscoverySignal("s1",DiscoveryStrategy.MISSING_LINK,("g1",),"x",.8,{"statement":"A -> B"})
    c=CandidateGenerator("r").generate([g],[s])[0]; e=DiscoveryEngineV22([c])
    with pytest.raises(ValueError): e.triage(c.candidate_id,"verified","premature")
    e.triage(c.candidate_id,"triaged","queued"); e.triage(c.candidate_id,"active","research")
    assert e.frontier()[0].state is CandidateState.ACTIVE

def test_failure_penalty_downranks():
    g=KnowledgeGap("g1","gap","P","gap")
    a=DiscoverySignal("a",DiscoveryStrategy.MISSING_LINK,("g1",),"a",.9,{"statement":"A -> B","failure_penalty":0})
    b=DiscoverySignal("b",DiscoveryStrategy.MISSING_LINK,("g1",),"b",.9,{"statement":"C -> D","failure_penalty":1})
    assert CandidateGenerator("r").generate([g],[a,b])[0].statement=="A -> B"
