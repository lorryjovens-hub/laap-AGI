from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AxiomAudit:
    declaration: str
    axioms: tuple[str, ...]
    raw_output: str

    @property
    def is_axiom_free(self) -> bool:
        return not self.axioms


def parse_axiom_audit(declaration: str, output: str) -> AxiomAudit:
    """Parse Lean '#print axioms <declaration>' output conservatively.

    Lean emits a line such as '#print axioms foo uses Classical.choice'.
    We only classify explicit 'uses' tokens; unknown output is retained and
    therefore never upgraded to an axiom-free claim.
    """
    axioms: tuple[str, ...] = ()
    for line in output.splitlines():
        if "uses" not in line:
            continue
        suffix = line.split("uses", 1)[1].strip()
        if suffix:
            axioms = tuple(sorted(x for x in suffix.replace(",", " ").split() if x))
    return AxiomAudit(declaration=declaration, axioms=axioms, raw_output=output)


def render_axiom_command(declaration: str) -> str:
    if not declaration.strip():
        raise ValueError("declaration is required")
    return f"#print axioms {declaration}"
