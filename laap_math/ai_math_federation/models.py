from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
class VerificationLevel(StrEnum):
    CLAIMED="claimed"; MACHINE_CHECKED="machine_checked"; INDEPENDENTLY_CHECKED="independently_checked"; EXPERT_REVIEWED="expert_reviewed"; ACCEPTED="accepted"
@dataclass(frozen=True)
class AIResearchSource:
    source_id:str; publisher:str; name:str; url:str; license:str|None=None; revision:str|None=None
@dataclass(frozen=True)
class AIResearchArtifact:
    artifact_id:str; source_id:str; title:str; url:str; domain:str; ai_system:str
    claim_status:str; verification:VerificationLevel; formal_url:str|None=None
    source_revision:str|None=None; tags:tuple[str,...]=(); metadata:dict[str,str]=field(default_factory=dict)
