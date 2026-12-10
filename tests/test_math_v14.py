from laap_math.research_intelligence import ResearchIntelligence


class FakeGraph:
    def neighborhood(self, canonical_id, depth=1):
        return [{"source_id": canonical_id, "relation": "depends_on", "target_id": "b"}]


def test_context_is_bounded_and_provenance_aware():
    intelligence = ResearchIntelligence(
        FakeGraph(),
        lambda q, limit: [
            {
                "id": "a",
                "name": "Theorem A",
                "payload": {
                    "sources": [
                        {
                            "source_id": "mathlib",
                            "kind": "library",
                            "revision": "abc",
                            "provenance_hash": "h",
                        }
                    ]
                },
            }
        ],
    )
    context = intelligence.build_context("theorem", limit=4, depth=1)
    assert context.primary[0]["id"] == "a"
    assert context.graph_edges[0]["target_id"] == "b"
    assert context.sources[0].source_id == "mathlib"


def test_context_rejects_unbounded_inputs():
    intelligence = ResearchIntelligence(FakeGraph(), lambda q, limit: [])
    try:
        intelligence.build_context("x", limit=51)
    except ValueError:
        pass
    else:
        raise AssertionError("expected bounded input validation")
