from laap_math.models import EntityType, MathEdge, MathEntity
from laap_math.storage.memory import MemoryStore
from laap_math.provenance import content_hash
from laap_math.graph import MathematicalUniverseGraph
from laap_math.retrieval import HybridRetriever

def test_memory_store():
    s=MemoryStore()
    e=MathEntity("math:x",EntityType.OBJECT,"Prime")
    s.put_entity(e)
    assert s.get_entity("math:x").name=="Prime"

def test_content_hash_is_stable():
    assert content_hash({"b":2,"a":1})==content_hash({"a":1,"b":2})

def test_hybrid_retrieval_and_graph_expansion():
    g=MathematicalUniverseGraph()
    a=g.add_entity(MathEntity("math:group",EntityType.STRUCTURE,"Group","algebraic structure"))
    b=g.add_entity(MathEntity("math:ring",EntityType.STRUCTURE,"Ring","algebraic structure"))
    g.add_edge(MathEdge(a.id,"related_to",b.id))
    r=HybridRetriever(g)
    hits=r.lexical("Group")
    assert hits and hits[0].entity.id=="math:group"
    expanded=r.expand(hits)
    assert any(h.entity.id=="math:ring" for h in expanded)
