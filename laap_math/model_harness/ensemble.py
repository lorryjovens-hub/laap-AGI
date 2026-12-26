from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping, Sequence
from .models import ModelResponse

@dataclass(frozen=True)
class EnsembleResult:
    responses: tuple[ModelResponse,...]
    consensus: str
    confidence: float

class MathModelEnsemble:
    def combine(self, responses: Sequence[ModelResponse]) -> EnsembleResult:
        if not responses: raise ValueError("responses are required")
        # Consensus is contextual evidence only; it never implies formal verification.
        texts=tuple(r.text for r in responses)
        counts: dict[str,int]={t:texts.count(t) for t in set(texts)}
        consensus=max(counts,key=counts.get)
        confidence=counts[consensus]/len(texts)
        return EnsembleResult(tuple(responses),consensus,confidence)
