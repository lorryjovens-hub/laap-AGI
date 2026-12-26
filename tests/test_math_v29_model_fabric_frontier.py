from laap_math.model_fabric import ModelCapabilityProfile, ModelFabric, ModelPerformance
from laap_math.model_harness.models import MathTaskType, ModelRequest
from laap_math.discovery_engine import DiscoveryCandidate, DiscoveryStrategy, CandidateState
from laap_math.frontier import FrontierEngine

def test_model_fabric_prefers_historical_success():
    p1=ModelCapabilityProfile("weak",frozenset({MathTaskType.PROOF_SEARCH}),quality_prior=.4,reliability_prior=.4)
    p2=ModelCapabilityProfile("strong",frozenset({MathTaskType.PROOF_SEARCH}),quality_prior=.7,reliability_prior=.7)
    fabric=ModelFabric([p1,p2])
    fabric.record(ModelPerformance("weak",MathTaskType.PROOF_SEARCH,10,2,0))
    fabric.record(ModelPerformance("strong",MathTaskType.PROOF_SEARCH,10,9,6))
    assert fabric.select(ModelRequest(MathTaskType.PROOF_SEARCH,"prove P")).model_id=="strong"

def test_frontier_penalizes_known_dead_ends():
    c=DiscoveryCandidate("c1","P",DiscoveryStrategy.GENERALIZATION,CandidateState.ACTIVE,(),(),{"frontier_relevance":.9,"novelty":.8,"formalizability":.7,"tractability":.7,"information_gain":.8,"evidence_density":.6,"counterexample_risk":.1,"duplication_penalty":0,"failure_penalty":0},"fp")
    e=FrontierEngine()
    assert e.score(c,failure_count=0).total>e.score(c,failure_count=5).total

def test_frontier_deterministic():
    c=DiscoveryCandidate("a","A",DiscoveryStrategy.ANALOGY,CandidateState.PROPOSED,(),(),{"frontier_relevance":.5},"a")
    assert FrontierEngine().rank([c])[0].candidate_id=="a"
