from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class ProofStatus(str, Enum):
    UNFORMALIZED = "unformalized"
    FORMALIZED = "formalized"
    CHECKED = "checked"
    KERNEL_VERIFIED = "kernel_verified"
    FAILED = "failed"

@dataclass(frozen=True)
class FormalDeclaration:
    declaration_id: str
    name: str
    kind: str
    statement: str
    source_file: str | None = None
    module: str | None = None
    lean_version: str | None = None
    mathlib_version: str | None = None
    proof_status: ProofStatus = ProofStatus.UNFORMALIZED
    dependencies: tuple[str, ...] = ()
    axioms: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)
