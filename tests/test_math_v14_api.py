from dataclasses import dataclass

from laap_math.api.app import create_app
from laap_math.research_intelligence import ResearchContext, ResearchSource


@dataclass
class FakeIntelligence:
    class Graph:
        def neighborhood(self, canonical_id, depth):
            return [{"source_id": canonical_id, "relation": "depends_on", "target_id": "b"}]

    graph_service = Graph()

    def build_context(self, q, limit, depth, formal_limit):
        return ResearchContext(
            query=q,
            primary=({"id": "a", "name": "A"},),
            graph_edges=({"source_id": "a", "target_id": "b", "relation": "depends_on"},),
            formal_declarations=(),
            sources=(ResearchSource("mathlib", "library", "rev"),),
        )


def test_create_app_exposes_v14_routes():
    class FakeService:
        graph = object()
        memory = None

        def entity(self, entity_id):
            return {"id": entity_id}

    app = create_app(FakeService(), FakeIntelligence())
    paths = {route.path for route in app.routes}
    assert "/ready" in paths
    assert "/api/v1/research/context" in paths
    assert "/api/v1/graph/{canonical_id}/neighbors" in paths
