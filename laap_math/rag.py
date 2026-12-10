"""V0.6 mathematical RAG: lexical + graph + deterministic vector retrieval.

Embeddings are provider-neutral. The default hash embedder is deterministic and
dependency-free for local development; production can inject a semantic embedding provider.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import hashlib, math, re
from typing import Protocol, Iterable
from .models import MathEntity
from .graph import MathematicalUniverseGraph

_TOKEN = re.compile(r"[A-Za-z0-9_]+|[\u3400-\u9fff]+")

@dataclass(frozen=True, slots=True)
class Document:
    id: str
    title: str
    text: str
    kind: str = "math"
    entity_id: str | None = None
    source_id: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)

@dataclass(frozen=True, slots=True)
class RAGHit:
    id: str
    title: str
    text: str
    score: float
    channels: tuple[str, ...]
    entity_id: str | None = None
    kind: str = "math"
    source_id: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)

class EmbeddingProvider(Protocol):
    dimensions: int
    def embed(self, text: str) -> list[float]: ...

class HashEmbedding:
    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions
    def embed(self, text: str) -> list[float]:
        vector=[0.0]*self.dimensions
        for token in _TOKEN.findall(text.lower()):
            digest=hashlib.sha256(token.encode("utf-8")).digest()
            idx=int.from_bytes(digest[:4],"big") % self.dimensions
            vector[idx]+=1.0
        norm=math.sqrt(sum(x*x for x in vector)) or 1.0
        return [x/norm for x in vector]

def _cosine(a:list[float], b:list[float])->float:
    return sum(x*y for x,y in zip(a,b))

class RAGIndex:
    def __init__(self, embedding: EmbeddingProvider|None=None) -> None:
        self.embedding=embedding or HashEmbedding()
        self.documents: dict[str,Document]={}
        self.vectors: dict[str,list[float]]={}
    def upsert(self, document:Document)->None:
        self.documents[document.id]=document
        self.vectors[document.id]=self.embedding.embed(document.title+"\n"+document.text)
    def index_entities(self, entities:Iterable[MathEntity])->None:
        for e in entities:
            self.upsert(Document(
                id=f"entity:{e.id}", title=e.name, text=e.statement,
                kind=e.type.value, entity_id=e.id,
                metadata={"status":e.status.value, **{k:str(v) for k,v in e.metadata.items()}}
            ))
    def lexical(self, query:str, limit:int=20)->list[RAGHit]:
        terms=set(_TOKEN.findall(query.lower()))
        hits=[]
        for d in self.documents.values():
            hay=(d.title+" "+d.text).lower()
            score=sum(1 for t in terms if t in hay)/max(1,len(terms))
            if score:
                hits.append(RAGHit(d.id,d.title,d.text,float(score),("lexical",),d.entity_id,d.kind,d.source_id,d.metadata))
        return sorted(hits,key=lambda x:x.score,reverse=True)[:limit]
    def vector(self, query:str, limit:int=20)->list[RAGHit]:
        q=self.embedding.embed(query); hits=[]
        for d in self.documents.values():
            score=_cosine(q,self.vectors[d.id])
            if score>0:
                hits.append(RAGHit(d.id,d.title,d.text,score,("vector",),d.entity_id,d.kind,d.source_id,d.metadata))
        return sorted(hits,key=lambda x:x.score,reverse=True)[:limit]
    def search(self, query:str, limit:int=20)->list[RAGHit]:
        lexical=self.lexical(query,max(limit*2,20)); vector=self.vector(query,max(limit*2,20))
        merged:dict[str,RAGHit]={}
        for rank,h in enumerate(lexical):
            merged[h.id]=RAGHit(h.id,h.title,h.text,1.0/(rank+1),h.channels,h.entity_id,h.kind,h.source_id,h.metadata)
        for rank,h in enumerate(vector):
            score=1.0/(rank+1)
            if h.id in merged:
                old=merged[h.id]
                merged[h.id]=RAGHit(h.id,h.title,h.text,old.score+score,tuple(sorted(set(old.channels+h.channels))),h.entity_id,h.kind,h.source_id,h.metadata)
            else:
                merged[h.id]=RAGHit(h.id,h.title,h.text,score,h.channels,h.entity_id,h.kind,h.source_id,h.metadata)
        return sorted(merged.values(),key=lambda x:x.score,reverse=True)[:limit]

class GraphRAG:
    def __init__(self, graph:MathematicalUniverseGraph, index:RAGIndex|None=None)->None:
        self.graph=graph; self.index=index or RAGIndex(); self.index.index_entities(graph.entities.values())
    def refresh(self)->None:
        self.index.index_entities(self.graph.entities.values())
    def search(self, query:str, limit:int=20, expand_depth:int=1)->list[RAGHit]:
        base=self.index.search(query,limit)
        by_id={h.entity_id:h for h in base if h.entity_id}
        for h in base:
            if not h.entity_id: continue
            for e in self.graph.subgraph(h.entity_id,expand_depth).values():
                if e.id not in by_id:
                    by_id[e.id]=RAGHit(f"entity:{e.id}",e.name,e.statement,h.score*0.35,("graph",),e.id,e.type.value,metadata={"status":e.status.value})
        return sorted(by_id.values(),key=lambda x:x.score,reverse=True)[:limit]
