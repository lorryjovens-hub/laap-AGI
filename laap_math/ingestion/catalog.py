from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class PublicSourceSpec:
    source_id: str
    name: str
    source_kind: str
    canonical_uri: str
    license: str | None
    update_strategy: str

PUBLIC_MATH_SOURCES: tuple[PublicSourceSpec, ...] = (
    PublicSourceSpec("openalex","OpenAlex","scholarly_graph","https://openalex.org","CC0","cursor"),
    PublicSourceSpec("arxiv","arXiv","research_archive","https://arxiv.org","per-source","cursor"),
    PublicSourceSpec("oeis","OEIS","mathematical_database","https://oeis.org","per-source","incremental"),
    PublicSourceSpec("lmfdb","LMFDB","mathematical_database","https://www.lmfdb.org","per-source","revision"),
    PublicSourceSpec("mathlib","Mathlib","formal_library","https://github.com/leanprover-community/mathlib4","Apache-2.0","git_revision"),
    PublicSourceSpec("formal-conjectures","Formal Conjectures","formal_benchmark","https://github.com/google-deepmind/formal-conjectures","Apache-2.0","git_revision"),
    PublicSourceSpec("minif2f","miniF2F","formal_benchmark","https://github.com/openai/miniF2F","MIT","git_revision"),
)
def catalog() -> tuple[PublicSourceSpec, ...]: return PUBLIC_MATH_SOURCES
