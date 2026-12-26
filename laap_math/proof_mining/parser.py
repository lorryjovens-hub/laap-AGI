from __future__ import annotations
import re
from .models import ProofArtifact,ProofClaim,ProofNode

class ProofParser:
    CLAIM_PATTERNS=(re.compile(r"(?im)^\s*(?:theorem|lemma|proposition|corollary|claim)\s*[:.-]?\s*(.+)$"),re.compile(r"(?im)^\s*#?\s*(?:theorem|lemma|proposition|corollary)\s+(.+)$"))
    def parse(self,artifact:ProofArtifact)->tuple[tuple[ProofClaim,...],tuple[ProofNode,...]]:
        text=artifact.text or ""
        claims=[]; nodes=[]; seen=set()
        for i,line in enumerate(text.splitlines()):
            line=line.strip()
            if not line: continue
            m=next((p.search(line) for p in self.CLAIM_PATTERNS if p.search(line)),None)
            if m:
                statement=m.group(1).strip()
                key=" ".join(statement.split()).lower()
                if key in seen: continue
                seen.add(key); cid=f"{artifact.artifact_id}:claim:{len(claims)+1}"
                claims.append(ProofClaim(cid,artifact.artifact_id,statement,order=i,confidence=.8))
                nodes.append(ProofNode(f"{artifact.artifact_id}:node:{len(nodes)+1}",artifact.artifact_id,"claim",statement,i,cid))
        if not claims:
            first=" ".join(text.split())[:500]
            if first:
                cid=f"{artifact.artifact_id}:claim:1"; claims=[ProofClaim(cid,artifact.artifact_id,first,"claim",0,.2)]
                nodes.append(ProofNode(f"{artifact.artifact_id}:node:1",artifact.artifact_id,"claim",first,0,cid))
        for i,line in enumerate(text.splitlines()):
            low=line.lower().strip()
            if any(k in low for k in ("proof","because","therefore","hence","it follows","thus")):
                nodes.append(ProofNode(f"{artifact.artifact_id}:node:{len(nodes)+1}",artifact.artifact_id,"proof_step",line,i))
        return tuple(claims),tuple(nodes)
