from laap_math.formal import FormalDeclaration, ProofDependencyGraph, ProofStatus
from laap_math.ingestion import IngestionPipeline, SourceRegistry, SourceRecord
from laap_math.ingestion.connectors import StaticConnector
from laap_math.problems import Claim, ClaimStatus

def test_source_registry_and_pipeline_deduplicate():
    r = SourceRecord("demo", "https://example.org/x", "paper", "x", "paper", {"name": "X"})
    c = StaticConnector("demo", "paper", [r, r])
    reg = SourceRegistry(); reg.register(c)
    sink = []
    result = IngestionPipeline(sink=sink.append).ingest(reg.get("demo"))
    assert result.fetched == 2 and result.accepted == 1 and result.duplicates == 1
    assert sink == [{"name": "X"}]

def test_proof_dependency_graph():
    g = ProofDependencyGraph()
    g.add(FormalDeclaration("d", "foo", "theorem", "P",
                            proof_status=ProofStatus.KERNEL_VERIFIED,
                            dependencies=("a",)))
    g.add(FormalDeclaration("a", "bar", "lemma", "Q", dependencies=("b",)))
    g.add(FormalDeclaration("b", "baz", "definition", "R"))
    assert [x.declaration_id for x in g.transitive_dependencies("d")] == ["a", "b"]

def test_claim_keeps_status_separate():
    claim = Claim("c", "P is true", ClaimStatus.OPEN, formal_declaration_id="d")
    assert claim.status is ClaimStatus.OPEN and claim.formal_declaration_id == "d"
