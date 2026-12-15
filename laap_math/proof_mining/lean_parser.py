from __future__ import annotations
from dataclasses import dataclass
import re
from .models import ProofNode,ProofEdge
_DECL=re.compile(r"^\s*(?:private\s+|protected\s+|noncomputable\s+|unsafe\s+)*(theorem|lemma|example|def|abbrev|opaque)\s+([A-Za-z_][A-Za-z0-9_'.]*)")
_IMPORT=re.compile(r"^\s*import\s+([A-Za-z0-9_.'/-]+)")
_REF=re.compile(r"\b([A-Za-z_][A-Za-z0-9_'.]*)\b")
@dataclass(frozen=True)
class LeanDeclaration:
    declaration_id:str; kind:str; name:str; line:int; text:str
@dataclass(frozen=True)
class LeanProofGraph:
    declarations:tuple[LeanDeclaration,...]; nodes:tuple[ProofNode,...]; edges:tuple[ProofEdge,...]; imports:tuple[str,...]
class LeanProofParser:
    def parse(self,artifact_id:str,source:str)->LeanProofGraph:
        lines=source.splitlines(); imports=[]; decls=[]; nodes=[]; current=None
        for i,line in enumerate(lines):
            m=_IMPORT.match(line)
            if m: imports.append(m.group(1)); continue
            m=_DECL.match(line)
            if m:
                kind,name=m.groups(); d=LeanDeclaration(f"{artifact_id}:decl:{name}",kind,name,i,line.strip())
                decls.append(d); nodes.append(ProofNode(d.declaration_id,artifact_id,kind,line.strip(),i)); current=d; continue
            if current and line.strip() and not line.lstrip().startswith("--"):
                if any(k in line for k in ("by"," := ","exact ","apply ","rw ")):
                    nodes.append(ProofNode(f"{artifact_id}:step:{i}",artifact_id,"tactic",line.strip(),i,current.declaration_id))
        names={d.name:d for d in decls}; edges=[]
        for d in decls:
            end=next((x.line for x in decls if x.line>d.line),len(lines))
            refs=sorted(set(_REF.findall("\n".join(lines[d.line+1:end]))))
            for ref in refs:
                if ref in names and ref!=d.name: edges.append(ProofEdge(d.declaration_id,names[ref].declaration_id,"depends_on",1.0))
        return LeanProofGraph(tuple(decls),tuple(nodes),tuple(edges),tuple(sorted(set(imports))))
