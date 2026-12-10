from types import SimpleNamespace
from laap_math.graph_resolution import EntityResolver
from laap_math.graph_builder import GraphBuilder

def rec(**payload):
    return SimpleNamespace(canonical_id="c1",source_id="s",external_id="e",record_type="theorem",payload=payload,provenance_hash="p")

def test_exact_identifier_wins():
    r=EntityResolver().resolve("theorem",{"doi":"10/x","title":"A"},{"c2":{"doi":"10/x","title":"Other"}})
    assert r.canonical_id=="c2" and not r.ambiguous

def test_ambiguous_fingerprint_never_merges():
    r=EntityResolver().resolve("theorem",{"title":"Same"},{"a":{"title":"Same"},"b":{"title":"Same"}})
    assert r.canonical_id is None and r.ambiguous

def test_graph_builder_is_idempotent_shape():
    result,node,edges=GraphBuilder().build(rec(title="T",dependencies=["d1"]),{})
    assert result.canonical_id=="c1" and node.record_type=="theorem"
    assert edges[0].relation=="depends_on"
