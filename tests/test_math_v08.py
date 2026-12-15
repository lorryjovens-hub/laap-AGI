from pathlib import Path
from laap_math.formal.federation import FormalSource, FormalSourceKind
from laap_math.formal.ingestion import FormalCorpusIndex, LeanSourceScanner
from laap_math.formal.rag import HybridFormalRetriever, RAGContextBuilder
from laap_math.formal.theorem_graph import FormalTheoremGraph
from laap_math.formal.models import FormalDeclaration

def test_scanner_indexes_declarations(tmp_path: Path):
    p = tmp_path / "Example.lean"
    p.write_text("import Mathlib\n\ntheorem add_zero_demo (n : Nat) : n + 0 = n := by simp\n", encoding="utf-8")
    source = FormalSource("mathlib", FormalSourceKind.LIBRARY, "https://github.com/leanprover-community/mathlib4", "rev-1")
    records = LeanSourceScanner().scan_file(p, source)
    assert len(records) == 1
    assert records[0].name == "add_zero_demo"
    assert records[0].content_hash

def test_rag_builds_theorem_neighborhood(tmp_path: Path):
    source = FormalSource("demo", FormalSourceKind.PROJECT, "local", "rev-1")
    corpus = FormalCorpusIndex()
    p = tmp_path / "Demo.lean"
    p.write_text("lemma base (n : Nat) : n = n := by rfl\ntheorem target (n : Nat) : n = n := by exact base n\n", encoding="utf-8")
    for r in LeanSourceScanner().scan_file(p, source): corpus.upsert(r)
    records = list(corpus.records.values())
    graph = FormalTheoremGraph()
    for r in records:
        graph.add(FormalDeclaration(
            declaration_id=r.declaration_id,
            name=r.name,
            kind=r.kind,
            statement=r.statement,
            proof_status=r.proof_status,
        ))
    graph.edges.add(__import__("laap_math.formal.theorem_graph", fromlist=["TheoremEdge"]).TheoremEdge(
        records[1].declaration_id, records[0].declaration_id,
        __import__("laap_math.formal.theorem_graph", fromlist=["FormalRelation"]).FormalRelation.DEPENDS_ON,
    ))
    context = RAGContextBuilder(corpus, HybridFormalRetriever(corpus, graph)).build("target")
    assert context.primary[0].name == "target"
    assert any(r.name == "base" for r in context.neighborhood)
