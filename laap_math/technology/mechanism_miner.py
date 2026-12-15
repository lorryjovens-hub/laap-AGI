from __future__ import annotations

from ..application_translation import MathematicalInsight
from .models import Mechanism


class MechanismMiner:
    """Deterministic first-pass mechanism extraction.

    This intentionally starts conservative: the extracted mechanism is a
    research hypothesis, not an assertion that a theorem improves a system.
    """

    def extract(self, insight: MathematicalInsight) -> Mechanism:
        if not insight.verified:
            raise ValueError("only verified mathematical insights can be mined")

        levers: list[str] = []
        text = f"{insight.title} {insight.mechanism}".lower()
        if "search" in text or "proof" in text:
            levers.extend(["search-space pruning", "branch ranking"])
        if "complexity" in text or "structure" in text:
            levers.extend(["budget allocation", "representation selection"])
        if not levers:
            levers.append("algorithmic decision rule")

        return Mechanism(
            mechanism_id=f"mechanism:{insight.insight_id}",
            insight_id=insight.insight_id,
            statement=insight.mechanism,
            engineering_levers=tuple(dict.fromkeys(levers)),
            provenance=(insight.insight_id,),
        )
