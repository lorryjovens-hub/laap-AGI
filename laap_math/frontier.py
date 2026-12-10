from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from .models import MathEntity

@dataclass(frozen=True)
class FrontierSignal:
    topic: str
    open_claims: int
    recent_entities: int
    formalized_entities: int
    score: float

class ResearchFrontier:
    def score(self, entities: Iterable[MathEntity]) -> tuple[FrontierSignal, ...]:
        groups: dict[str, list[MathEntity]] = {}
        for entity in entities:
            topic = str(entity.metadata.get("topic", "unknown"))
            groups.setdefault(topic, []).append(entity)
        signals = []
        for topic, items in groups.items():
            open_claims = sum(e.type.value == "conjecture" and e.status.value in {"open", "proposed"} for e in items)
            recent = len(items)
            formalized = sum(bool(e.metadata.get("formal_declaration_id")) for e in items)
            score = (2.0 * open_claims + recent) / max(1.0, 1.0 + formalized)
            signals.append(FrontierSignal(topic, open_claims, recent, formalized, score))
        return tuple(sorted(signals, key=lambda x: (-x.score, x.topic)))
