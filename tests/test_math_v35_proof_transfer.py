from laap_math.proof_mining.mathlib_graph import MathlibDeclaration,DeclarationKind,MathlibGraphBuilder
from laap_math.proof_mining.models import ProofPattern
from laap_math.proof_mining.transfer import ProofTransferEngine
from laap_math.proof_mining.transfer_service import ProofTransferService

def test_mathlib_graph_is_deterministic():
    a=MathlibDeclaration("A",DeclarationKind.LEMMA,"rev1","Mathlib/A.lean",1,"lemma A",())
    b=MathlibDeclaration("B",DeclarationKind.THEOREM,"rev1","Mathlib/B.lean",2,"theorem B",("A",))
    g=MathlibGraphBuilder().build([b,a],"rev1")
    assert g.edges[0].source==b.declaration_id
    assert g.dependencies(b.declaration_id)[0].name=="A"
    assert g.digest==MathlibGraphBuilder().build([a,b],"rev1").digest

def test_transfer_is_proposal_only():
    a=MathlibDeclaration("number_theory.A",DeclarationKind.LEMMA,"r","A.lean",1)
    b=MathlibDeclaration("number_theory.B",DeclarationKind.THEOREM,"r","B.lean",2)
    p=ProofPattern("p","a",("induction",),("reduction",),1,0,.8)
    c=ProofTransferEngine().propose(a,b,p)
    assert c.transfer_score>0
    assert c.metadata["proposed_only"] is True
    d=ProofTransferService().discover(a,b,p)
    assert d.signal.strategy.value=="analogy"
    assert d.gap.metadata["requires_formal_verification"] is True
