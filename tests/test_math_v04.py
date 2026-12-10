from laap_math.discovery import DiscoveryEngine, Hypothesis
from laap_math.graph import MathematicalUniverseGraph
from laap_math.models import EntityType, MathEdge, MathEntity, Status

def test_graph_and_relations():
    g=MathematicalUniverseGraph()
    a=g.add_entity(MathEntity("math:group",EntityType.STRUCTURE,"Group"))
    b=g.add_entity(MathEntity("math:abelian",EntityType.STRUCTURE,"Abelian Group"))
    g.add_edge(MathEdge(a.id,"specializes",b.id))
    assert g.neighbors(a.id)[0].id==b.id

def test_counterexample_changes_status():
    g=MathematicalUniverseGraph(); engine=DiscoveryEngine(g)
    h=Hypothesis("conj:test","All integers are even.")
    engine.register_hypothesis(h)
    result=engine.search_counterexample(h,range(5),lambda x:x%2==0)
    assert result.found and result.witness=="1"
    engine.apply_counterexample(h.id,result)
    assert g.entities[h.id].status==Status.DISPROVED
