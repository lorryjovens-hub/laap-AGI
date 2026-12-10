from laap_math.discovery import DiscoveryEngine, Hypothesis
from laap_math.graph import MathematicalUniverseGraph
from laap_math.models import EntityType, MathEdge, MathEntity

graph = MathematicalUniverseGraph()
group = graph.add_entity(MathEntity("math:group", EntityType.STRUCTURE, "Group"))
abelian = graph.add_entity(MathEntity("math:abelian-group", EntityType.STRUCTURE, "Abelian Group"))
graph.add_edge(MathEdge(group.id, "specializes", abelian.id))

engine = DiscoveryEngine(graph)
hypothesis = Hypothesis("conj:integers-even", "All integers are even.")
engine.register_hypothesis(hypothesis)
result = engine.search_counterexample(hypothesis, range(10), lambda x: x % 2 == 0)
engine.apply_counterexample(hypothesis.id, result)

print("MUG entities:", len(graph.entities))
print("counterexample:", result.witness)
print("status:", graph.entities[hypothesis.id].status.value)
