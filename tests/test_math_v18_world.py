import pytest
from laap_math.mug import MathematicalUniverseGraph
from laap_math.mug_runtime import MUGRuntime,MUGMutation,MutationKind
from laap_math.mug_evidence import *
from laap_math.mug_research_world import MUGResearchWorld,ResearchWorldProjector
from laap_math.formal.models import FormalDeclaration,ProofStatus
from laap_math.formal.theorem_graph import FormalTheoremGraph

def test_runtime_is_copy_on_write_on_failure():
    graph=MathematicalUniverseGraph(); rt=MUGRuntime(graph)
    m1=MUGMutation("1",MutationKind.ADD_NODE,"agent",{"node":{"node_id":"a","kind":"concept","label":"A","canonical_id":"a"}},"")
    with pytest.raises(KeyError): rt.apply([m1,MUGMutation("2",MutationKind.ADD_EDGE,"agent",{"edge":{"source":"a","target":"missing","kind":"depends_on"}},"")],"r1")
    assert graph.nodes=={} and rt.revisions==[]

def test_trace_hash_chain():
    from laap_math.research_trace import ResearchTrace
    t=ResearchTrace(); e1=t.emit("run","query",{"q":"prime"}); e2=t.emit("run","verify",{"ok":True})
    assert e2.previous_hash==e1.event_hash and len(e2.event_hash)==64

def test_kernel_evidence_boundary():
    with pytest.raises(ValueError):
        MUGEvidenceLink("l","n","e",EvidenceKind.LEAN_KERNEL,EvidenceTrust.VERIFIED,"x",verified=False)

def test_project_verified_theorem():
    d=FormalDeclaration("d1","theoremOne","theorem","P",proof_status=ProofStatus.KERNEL_VERIFIED)
    g=FormalTheoremGraph(); g.add(d)
    mug=MathematicalUniverseGraph(); ResearchWorldProjector(mug).project_theorem_graph(g)
    assert mug.nodes["theorem:d1"].status=="kernel_verified"
