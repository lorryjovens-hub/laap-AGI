import pytest
from laap_math.mug import MathematicalUniverseGraph
from laap_math.mug_runtime import MUGRuntime,MUGMutation,MutationKind
from laap_math.entity_resolution import DeterministicEntityResolver,IdentityCandidate
from laap_math.conjectures import ConjectureLifecycle,ConjectureState

def test_mug_runtime_revision_and_hash():
    rt=MUGRuntime(MathematicalUniverseGraph())
    rev=rt.apply([MUGMutation("1",MutationKind.ADD_NODE,"agent",{"node":{"node_id":"a","kind":"concept","label":"Group","canonical_id":"group"}},"")],"r1")
    assert rev.revision=="r1" and len(rev.graph_hash)==64

def test_entity_resolution_preserves_ambiguity():
    r=DeterministicEntityResolver().resolve("x",[IdentityCandidate("a","s1","x",.99,"exact"),IdentityCandidate("b","s2","x",.99,"exact")])
    assert r.canonical_id is None and r.ambiguous

def test_conjecture_lifecycle():
    c=ConjectureLifecycle(); c.transition("c1",ConjectureState.OPEN,"agent"); c.transition("c1",ConjectureState.FORMALIZED,"lean")
    with pytest.raises(ValueError): c.transition("c1",ConjectureState.SUPPORTED,"agent")
