from laap_math.models import MathEntity,EntityType,MathEdge
from laap_math.graph import MathematicalUniverseGraph
from laap_math.rag import RAGIndex,Document,GraphRAG,HashEmbedding
from laap_math.retrieval import HybridRetriever
from laap_math.formal.models import FormalDeclaration,ProofStatus
from laap_math.formal.graph import ProofDependencyGraph
from laap_math.theorem_retrieval import TheoremRetriever

def test_hash_embedding_is_deterministic():
    e=HashEmbedding(64); assert e.embed("prime number")==e.embed("prime number")

def test_rag_combines_lexical_and_vector():
    idx=RAGIndex(); idx.upsert(Document("d1","Prime numbers","A prime is an integer greater than one."))
    hits=idx.search("prime integer",5)
    assert hits and "lexical" in hits[0].channels

def test_graph_rag_expands_neighbors():
    g=MathematicalUniverseGraph()
    a=MathEntity("a",EntityType.THEOREM,"Prime theorem","Every prime...")
    b=MathEntity("b",EntityType.DEFINITION,"Prime","A prime integer...")
    g.add_entity(a); g.add_entity(b); g.add_edge(MathEdge("a","uses","b"))
    hits=GraphRAG(g).search("prime theorem",10)
    assert any(h.entity_id=="b" for h in hits)

def test_backward_compatible_retriever_api():
    g=MathematicalUniverseGraph(); g.add_entity(MathEntity("a",EntityType.THEOREM,"Prime theorem","prime"))
    assert HybridRetriever(g).search("prime")

def test_theorem_retrieval():
    pg=ProofDependencyGraph()
    pg.add(FormalDeclaration("t1","Prime theorem","theorem","Every prime...", "m.lean","Mathlib","4.0","x",ProofStatus.KERNEL_VERIFIED))
    assert TheoremRetriever(pg).search("prime")

def test_graph_edge_count():
    g=MathematicalUniverseGraph()
    g.add_entity(MathEntity("a",EntityType.OBJECT,"A"))
    g.add_entity(MathEntity("b",EntityType.OBJECT,"B"))
    g.add_edge(MathEdge("a","related_to","b"))
    assert len(g.edges)==1
