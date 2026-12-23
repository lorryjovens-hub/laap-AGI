from laap_math.proof_mining import ProofArtifact,ProofMiningService,ProofSimilarityEngine
from laap_math.proof_mining.discovery_bridge import CrossProofAnalogyEngine
from laap_math.proof_mining.mug_bridge import ProofMUGProjector
from laap_math.mug import MathematicalUniverseGraph
def test_mines_analytic_rh_strategy():
    a=ProofArtifact("a","RH","openai-math","r1","Theorem: Riemann hypothesis follows from a zero-free region. Proof by contradiction. We use an explicit formula and analytic estimate. Lean machine checked.")
    x=ProofMiningService().mine(a)
    assert "contradiction" in x["pattern"].strategies
    assert "zero_free_region" in x["pattern"].techniques
    assert x["pattern"].confidence>0
def test_similarity_and_analogy():
    s=ProofMiningService(); a=ProofArtifact("a","A","x","1","Theorem: use analytic estimate and explicit formula."); b=ProofArtifact("b","B","x","1","Lemma: use analytic estimate and explicit formula.")
    pa=s.mine(a)["pattern"]; pb=s.mine(b)["pattern"]; c=CrossProofAnalogyEngine(.2).discover(pa,(pb,),ProofSimilarityEngine())
    assert c and c[0].similarity>=.2
def test_mug_projection_does_not_verify():
    s=ProofMiningService(); a=ProofArtifact("a","A","x","1","Theorem: analytic estimate."); p=s.mine(a)["pattern"]
    g=MathematicalUniverseGraph(); out=ProofMUGProjector().project(g,p)
    assert g.nodes[out.pattern_node_id].status=="proposed"
