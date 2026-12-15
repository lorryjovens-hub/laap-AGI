from datetime import datetime,timezone
from laap_math.research_queue import MemoryResearchQueue,QueueItem,QueueState,ResearchWorker
from laap_math.evidence_signing import EvidenceManifest,HMACManifestSigner,sign_manifest,verify_manifest
from laap_math.vector_index import MemoryVectorIndex,VectorIndexMetadata
from laap_math.mug import MathematicalUniverseGraph,MUGNode,MUGNodeKind,MUGEdge,MUGEdgeKind
from laap_math.mug_visualization import build_mug_tile
from laap_math.mug_snapshot import snapshot_graph
from laap_math.evaluation_runner import EvaluationRunner

def test_queue_claim_and_ack():
    q=MemoryResearchQueue(); q.enqueue(QueueItem("j1",datetime.now(timezone.utc)))
    seen=[]; result=ResearchWorker(q,"w1",lambda j:seen.append(j)).run_once()
    assert result and result.state==QueueState.SUCCEEDED and seen==["j1"]

def test_queue_failure():
    q=MemoryResearchQueue(); q.enqueue(QueueItem("j2",datetime.now(timezone.utc),max_attempts=1))
    result=ResearchWorker(q,"w1",lambda _:(_ for _ in ()).throw(RuntimeError("boom"))).run_once()
    assert result and result.state==QueueState.FAILED

def test_manifest():
    m=EvidenceManifest("1","b1","h1","r1",("env1",),("src1",),("lean",)); s=HMACManifestSigner(b"secret")
    signed=sign_manifest(m,s); assert verify_manifest(signed,s) and signed.manifest_hash==m.manifest_hash

def test_vector():
    idx=MemoryVectorIndex(VectorIndexMetadata("idx","embed","v1",2,"math")); idx.upsert("a",[1.0,0.0]); idx.upsert("b",[0.0,1.0])
    assert idx.search([1.0,0.0],1)[0].object_id=="a"

def test_mug_tile():
    g=MathematicalUniverseGraph(); g.add_node(MUGNode("a",MUGNodeKind.CONCEPT,"Group","group")); g.add_node(MUGNode("b",MUGNodeKind.THEOREM,"Lagrange","lagrange"))
    g.add_edge(MUGEdge("a","b",MUGEdgeKind.IMPLIES)); t=build_mug_tile(g,"a",1)
    assert {n["node_id"] for n in t.nodes}=={"a","b"} and len(t.edges)==1

def test_eval():
    r=EvaluationRunner(lambda c:(c["ok"],set(c["expected"]),set(c["retrieved"]))).run("suite",[{"ok":True,"expected":["a"],"retrieved":["a","b"]}],.9)
    assert r.regression_ok and r.recall_at_k==1.0

def test_mug_snapshot_is_deterministic():
    g=MathematicalUniverseGraph()
    g.add_node(MUGNode("a",MUGNodeKind.CONCEPT,"Group","group"))
    g.add_node(MUGNode("b",MUGNodeKind.THEOREM,"Lagrange","lagrange"))
    g.add_edge(MUGEdge("a","b",MUGEdgeKind.IMPLIES))
    s1=snapshot_graph(g,"r1"); s2=snapshot_graph(g,"r1")
    assert s1.graph_hash==s2.graph_hash and s1.node_count==2 and s1.edge_count==1
