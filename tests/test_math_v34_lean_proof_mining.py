from laap_math.proof_mining import ProofArtifact
from laap_math.proof_mining.lean_parser import LeanProofParser
from laap_math.proof_mining.lean_mining_service import LeanProofMiningService
LEAN='''import Mathlib
theorem helper (n : Nat) : n = n := by rfl
theorem main (n : Nat) : n = n := by
  exact helper n
'''
def test_lean_declarations_and_dependency():
    g=LeanProofParser().parse("x",LEAN)
    assert [d.name for d in g.declarations]==["helper","main"]
    assert any(e.source.endswith(":main") and e.target.endswith(":helper") for e in g.edges)
    assert "Mathlib" in g.imports
def test_lean_mining_never_claims_kernel_verification():
    a=ProofArtifact("x","x","lean","r1",LEAN,formal_system="lean")
    out=LeanProofMiningService().mine(a)
    assert out["kernel_verified"] is False
