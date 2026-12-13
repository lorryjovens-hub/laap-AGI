from __future__ import annotations
from .lean_parser import LeanProofParser
from .mathlib_graph import MathlibDeclaration,DeclarationKind,MathlibGraph,MathlibGraphBuilder
from .models import ProofArtifact
from typing import Iterable

_KIND={"theorem":DeclarationKind.THEOREM,"lemma":DeclarationKind.LEMMA,"example":DeclarationKind.EXAMPLE,"def":DeclarationKind.DEFINITION,"abbrev":DeclarationKind.DEFINITION,"opaque":DeclarationKind.DEFINITION}

class LeanMathlibBridge:
    """Converts the deterministic Lean parser output into a revision-pinned Mathlib graph."""
    def __init__(self): self.parser=LeanProofParser(); self.builder=MathlibGraphBuilder()
    def build(self,artifact:ProofArtifact,source_revision:str)->MathlibGraph:
        parsed=self.parser.parse(artifact.artifact_id,artifact.text)
        names={d.name for d in parsed.declarations}
        declarations=[]
        for d in parsed.declarations:
            deps=tuple(sorted({e.target.split(":decl:",1)[-1] for e in parsed.edges if e.source==d.declaration_id and e.target.split(":decl:",1)[-1] in names}))
            declarations.append(MathlibDeclaration(d.name,_KIND.get(d.kind,DeclarationKind.OTHER),source_revision,artifact.metadata.get("source_path","unknown"),d.line,d.text,deps))
        return self.builder.build(declarations,source_revision)
