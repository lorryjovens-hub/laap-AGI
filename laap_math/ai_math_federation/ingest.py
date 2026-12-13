from __future__ import annotations
from dataclasses import asdict
from hashlib import sha256
import json
from .models import AIResearchArtifact, AIResearchSource
class AIMathFederation:
    def __init__(self,sources:tuple[AIResearchSource,...],artifacts:tuple[AIResearchArtifact,...]):
        self.sources={s.source_id:s for s in sources}; self.artifacts={a.artifact_id:a for a in artifacts}
    def canonical_record(self,artifact:AIResearchArtifact)->dict:
        if artifact.source_id not in self.sources: raise KeyError(artifact.source_id)
        payload=asdict(artifact); payload["tags"]=list(artifact.tags)
        payload["canonical_id"]="laap:research:ai_math:v1:sha256:"+sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
        return payload
    def export_manifest(self)->str:
        return json.dumps([self.canonical_record(a) for a in self.artifacts.values()],ensure_ascii=False,sort_keys=True,indent=2)
