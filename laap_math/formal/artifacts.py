from __future__ import annotations

from dataclasses import dataclass, field
import hashlib


@dataclass(frozen=True)
class ProofArtifact:
    artifact_id: str
    declaration_id: str
    source_id: str
    source_revision: str
    environment_hash: str
    proof_hash: str
    status: str
    theorem_statement: str
    dependencies: tuple[str, ...] = ()
    axioms: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)

    @staticmethod
    def compute_id(
        declaration_id: str,
        source_revision: str,
        environment_hash: str,
        proof_hash: str,
    ) -> str:
        payload = "\x00".join(
            (declaration_id, source_revision, environment_hash, proof_hash)
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


class ProofArtifactRegistry:
    """Content-addressed proof evidence index.

    The key includes the formal environment, so a proof checked under a
    different Lean/Mathlib environment is never silently reused as equivalent.
    """

    def __init__(self) -> None:
        self._artifacts: dict[str, ProofArtifact] = {}

    def put(self, artifact: ProofArtifact) -> None:
        expected = ProofArtifact.compute_id(
            artifact.declaration_id,
            artifact.source_revision,
            artifact.environment_hash,
            artifact.proof_hash,
        )
        if artifact.artifact_id != expected:
            raise ValueError("artifact_id does not match content identity")
        self._artifacts[artifact.artifact_id] = artifact

    def get(self, artifact_id: str) -> ProofArtifact | None:
        return self._artifacts.get(artifact_id)

    def find(
        self,
        *,
        declaration_id: str,
        environment_hash: str,
        proof_hash: str,
    ) -> ProofArtifact | None:
        for artifact in self._artifacts.values():
            if (
                artifact.declaration_id == declaration_id
                and artifact.environment_hash == environment_hash
                and artifact.proof_hash == proof_hash
            ):
                return artifact
        return None

    def all(self) -> tuple[ProofArtifact, ...]:
        return tuple(self._artifacts[k] for k in sorted(self._artifacts))
