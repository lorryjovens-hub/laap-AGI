from laap_math.graph_intelligence import GraphIntelligence
from laap_math.graph_versioning import GraphVersioning

def test_shortest_path_is_deterministic():
    edges=[{"source_id":"a","target_id":"b","relation":"depends_on"},
           {"source_id":"b","target_id":"c","relation":"depends_on"}]
    p=GraphIntelligence().shortest_path("a","c",edges)
    assert p and p.nodes==("a","b","c") and p.length==2

def test_consistency_detects_dangling_edges():
    issues=GraphIntelligence().consistency(["a"],[{"source_id":"a","target_id":"x","relation":"cites"}])
    assert issues[0].code=="DANGLING_TARGET"

def test_snapshot_is_stable():
    v=GraphVersioning()
    a=v.snapshot("s",[{"canonical_id":"a"}],[{"source_id":"a","target_id":"b","relation":"x"}])
    b=v.snapshot("s",[{"canonical_id":"a"}],[{"source_id":"a","target_id":"b","relation":"x"}])
    assert a.graph_hash==b.graph_hash
