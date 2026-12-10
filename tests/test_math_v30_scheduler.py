from laap_math.discovery_engine import DiscoveryCandidate,DiscoveryStrategy,CandidateState
from laap_math.frontier import FrontierEngine
from laap_math.model_fabric import ModelFabric
from laap_math.model_fabric.models import ModelCapabilityProfile
from laap_math.model_harness.models import MathTaskType,ModelRequest
from laap_math.research_scheduler import ResearchScheduler
from laap_math.research_queue import MemoryResearchQueue

def candidate():
    return DiscoveryCandidate("cand_1","Prove P",DiscoveryStrategy.GENERALIZATION,CandidateState.PROPOSED,("s",),(),{"frontier_relevance":.9,"novelty":.8,"formalizability":.8,"tractability":.7,"information_gain":.9,"evidence_density":.6,"counterexample_risk":.1,"duplication_penalty":0,"failure_penalty":0},"fp")

def test_plan_is_deterministic_and_bounded():
    p=ModelCapabilityProfile("m1",frozenset(MathTaskType),frozenset(),8192,.1,100,.9,.9)
    f=ModelFabric([p]); c=candidate(); fs=FrontierEngine().score(c)
    req=ModelRequest(MathTaskType.PROOF_SEARCH,"prove",context="x")
    s=ResearchScheduler(FrontierEngine(),f,MemoryResearchQueue())
    a=s.plan("obj",c,fs,req); b=s.plan("obj",c,fs,req)
    assert a.digest==b.digest and len(a.jobs)==7 and a.model_id=="m1"
    assert sum(not j.dependencies for j in a.jobs)==1

def test_enqueue_only_roots():
    p=ModelCapabilityProfile("m1",frozenset(MathTaskType),frozenset(),8192,.1,100,.9,.9)
    q=MemoryResearchQueue(); s=ResearchScheduler(FrontierEngine(),ModelFabric([p]),q)
    c=candidate(); plan=s.plan("obj",c,FrontierEngine().score(c),ModelRequest(MathTaskType.PROOF_SEARCH,"prove"))
    assert s.enqueue(plan)==1
    assert len(q.items)==1
