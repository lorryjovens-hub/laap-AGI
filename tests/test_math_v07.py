from laap_math.formal import FormalDeclaration, FormalTheoremGraph, FormalTheoremSearch, ProofCache, ProofStatus, ProofArtifact

def d(i, name, statement, deps=()):
    return FormalDeclaration(declaration_id=i, name=name, kind="theorem",
        statement=statement, proof_status=ProofStatus.KERNEL_VERIFIED,
        dependencies=tuple(deps))

def test_graph():
    g = FormalTheoremGraph()
    g.add(d("a", "Nat.add_zero", "n + 0 = n"))
    g.add(d("b", "example", "n + 0 = n", ("a",)))
    g.add(d("c", "example2", "n + 0 = n", ("b",)))
    assert [x.declaration.declaration_id for x in g.dependencies("c", True)] == ["a", "b"]
    assert [x.declaration.declaration_id for x in g.dependents("a")] == ["b"]

def test_search():
    g = FormalTheoremGraph()
    g.add(d("a", "Nat.add_zero", "n + 0 = n"), tags=("arithmetic",))
    g.add(d("b", "Nat.mul_one", "n * 1 = n"), tags=("arithmetic",))
    assert FormalTheoremSearch(g).search("Nat add zero")[0].declaration_id == "a"

def test_cache_environment_isolation():
    c = ProofCache()
    a = ProofArtifact(ProofArtifact.compute_id("a","rev","env-a","proof-a"),
        "a","mathlib","rev","env-a","proof-a","KERNEL_VERIFIED","n + 0 = n")
    c.put(a)
    assert c.get(declaration_id="a", environment_hash="env-a", proof_hash="proof-a") == a
    assert c.get(declaration_id="a", environment_hash="env-b", proof_hash="proof-a") is None
