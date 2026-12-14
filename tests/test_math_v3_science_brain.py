from laap_math.science_brain import *

def test_evidence_kernel_2_certificate():
    r=EvidenceKernel2().certify({"evidence_id":"e1","artifact_digest":"a","trace_digest":"t","environment_hash":"env","seeds":[1,2],"candidate_scores":[.9],"baseline_scores":[.8]})
    assert r.accepted and r.digest and r.seeds==(1,2)

def test_causal_graph_explains_chain():
    g=CapabilityCausalGraph()
    for x,k in [("math","insight"),("alg","algorithm"),("cap","capability")]: g.add_node(x,k)
    g.add_edge("math","alg","induces",.9,("e1",)); g.add_edge("alg","cap","implements",.8,("e2",))
    assert len(g.downstream("math"))==2

def test_memory_hypothesis_swarm():
    m=ResearchMemory().remember(MemoryItem("m1","failure","counterexample for theorem T",.9,tags=("T",)))
    hs=HypothesisEngine().generate("problem:T",["observation"],["missing invariant"],(m.memory_id,))
    tasks=ResearchSwarmCoordinator().plan(hs[0].__dict__)
    assert hs[0].falsifier and len(tasks)==5

def test_universe_projection():
    u=MathematicalUniverse().project([{"id":"a","kind":"theorem"},{"id":"b","kind":"algorithm"}])
    assert len(u)==2 and u[0].z != u[1].z
