from __future__ import annotations
from dataclasses import dataclass
from .artifacts import ProofArtifact

@dataclass(frozen=True)
class ProofCacheKey:
    declaration_id: str
    environment_hash: str
    proof_hash: str

class ProofCache:
    """Environment-sensitive proof evidence cache."""
    def __init__(self) -> None:
        self._items: dict[ProofCacheKey, ProofArtifact] = {}

    def put(self, artifact: ProofArtifact) -> None:
        self._items[ProofCacheKey(
            artifact.declaration_id, artifact.environment_hash, artifact.proof_hash)] = artifact

    def get(self, *, declaration_id: str, environment_hash: str,
            proof_hash: str) -> ProofArtifact | None:
        return self._items.get(
            ProofCacheKey(declaration_id, environment_hash, proof_hash))

    def __len__(self) -> int:
        return len(self._items)
