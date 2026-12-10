from laap_math.formal.artifacts import ProofArtifact, ProofArtifactRegistry
from laap_math.formal.federation import (
    FormalSource,
    FormalSourceKind,
    FormalSourceRegistry,
)
from laap_math.verification.lean.axioms import parse_axiom_audit, render_axiom_command


def test_formal_source_registry_requires_revision():
    registry = FormalSourceRegistry()
    registry.register(
        FormalSource(
            source_id="mathlib",
            name="Mathlib",
            kind=FormalSourceKind.LIBRARY,
            repository="https://github.com/leanprover-community/mathlib4",
            revision="fc4f59e577feb1a4956671bc04ac18aaaf8cd842",
        )
    )
    assert registry.get("mathlib").revision.startswith("fc4f59")
    assert registry.by_kind(FormalSourceKind.LIBRARY)[0].name == "Mathlib"


def test_proof_artifact_identity_is_environment_sensitive():
    proof_hash = "a" * 64
    env_a = "b" * 64
    artifact_id = ProofArtifact.compute_id("Nat.add_zero", "rev", env_a, proof_hash)
    artifact = ProofArtifact(
        artifact_id=artifact_id,
        declaration_id="Nat.add_zero",
        source_id="mathlib",
        source_revision="rev",
        environment_hash=env_a,
        proof_hash=proof_hash,
        status="KERNEL_VERIFIED",
        theorem_statement="n + 0 = n",
    )
    registry = ProofArtifactRegistry()
    registry.put(artifact)
    assert registry.find(
        declaration_id="Nat.add_zero", environment_hash=env_a, proof_hash=proof_hash
    ) == artifact
    assert registry.find(
        declaration_id="Nat.add_zero", environment_hash="c" * 64, proof_hash=proof_hash
    ) is None


def test_axiom_audit_is_conservative():
    audit = parse_axiom_audit(
        "foo",
        "#print axioms foo uses propext Classical.choice",
    )
    assert audit.axioms == ("Classical.choice", "propext")
    assert not audit.is_axiom_free
    assert render_axiom_command("foo") == "#print axioms foo"


def test_axiom_free_output():
    audit = parse_axiom_audit("foo", "#print axioms foo")
    assert audit.is_axiom_free
