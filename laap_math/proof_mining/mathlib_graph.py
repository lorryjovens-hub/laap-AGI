from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from hashlib import sha256
from typing import Iterable, Mapping
from ..identity.canonical import make_identity

class DeclarationKind(StrEnum):
    THEOREM="theorem"; LEMMA="lemma"; PROPOSITION="proposition"; COROLLARY="corollary"; DEFINITION="definition"; INSTANCE="instance"; EXAMPLE="example"; OTHER="other"

@dataclass(frozen=True)
class MathlibDeclaration:
    name:str
    kind:DeclarationKind
    source_revision:str
    source_path:str
    line:int
    statement:str=""
    dependencies:tuple[str,...]=()
    tags:tuple[str,...]=()
    metadata:Mapping[str,object]=field(default_factory=dict)
    @property
    def declaration_id(self)->str:
        return str(make_identity("formal","mathlib_declaration",{
            "name":self.name,"kind":self.kind.value,"source_revision":self.source_revision,
            "source_path":self.source_path,"line":self.line,"statement":self.statement,
        }))

@dataclass(frozen=True)
class DeclarationEdge:
    source:str; target:str; relation:str="depends_on"

@dataclass(frozen=True)
class MathlibGraph:
    declarations:tuple[MathlibDeclaration,...]
    edges:tuple[DeclarationEdge,...]
    source_revision:str
    digest:str
    def dependencies(self,declaration_id:str,transitive:bool=False)->tuple[MathlibDeclaration,...]:
        by={d.declaration_id:d for d in self.declarations}
        direct={e.target for e in self.edges if e.source==declaration_id}
        if transitive:
            seen=set(); stack=list(direct)
            while stack:
                x=stack.pop()
                if x in seen: continue
                seen.add(x); stack.extend(e.target for e in self.edges if e.source==x)
            direct=seen
        return tuple(by[x] for x in sorted(direct) if x in by)

class MathlibGraphBuilder:
    def build(self,declarations:Iterable[MathlibDeclaration],source_revision:str)->MathlibGraph:
        ds=tuple(sorted(declarations,key=lambda d:d.declaration_id))
        known={d.name:d for d in ds}
        edges=set()
        for d in ds:
            for dep in d.dependencies:
                if dep in known and dep!=d.name:
                    edges.add(DeclarationEdge(d.declaration_id,known[dep].declaration_id))
        raw="\n".join(f"{e.source}|{e.target}|{e.relation}" for e in sorted(edges,key=lambda x:(x.source,x.target,x.relation)))
        digest=sha256((source_revision+"\n"+raw).encode()).hexdigest()
        return MathlibGraph(ds,tuple(sorted(edges,key=lambda x:(x.source,x.target,x.relation))),source_revision,digest)
