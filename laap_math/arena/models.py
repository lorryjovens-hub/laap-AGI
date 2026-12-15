from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

class ParticipantKind(StrEnum):
    HUMAN="human"; AGENT="agent"; TEAM="team"; INSTITUTION="institution"
class ProblemStatus(StrEnum):
    OPEN="open"; ACTIVE="active"; SOLVED="solved"; VERIFIED="verified"; ARCHIVED="archived"
class ContributionKind(StrEnum):
    IDEA="idea"; LEMMA="lemma"; CONSTRUCTION="construction"; COUNTEREXAMPLE="counterexample"; PROOF="proof"; FORMAL_PROOF="formal_proof"; CRITIQUE="critique"; DATA="data"; SYNTHESIS="synthesis"
class ContributionStatus(StrEnum):
    PROPOSED="proposed"; REVIEWED="reviewed"; VERIFIED="verified"; REJECTED="rejected"

@dataclass(frozen=True)
class ResearchParticipant:
    participant_id:str
    display_name:str
    kind:ParticipantKind
    country_code:str|None=None
    organization:str|None=None
    agent_model:str|None=None
    metadata:dict[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ResearchProblem:
    problem_id:str
    title:str
    statement:str
    domain:str
    status:ProblemStatus=ProblemStatus.OPEN
    difficulty:float=0.5
    bounty_cents:int=0
    verification_contract:str="review"
    canonical_ref:str|None=None

@dataclass(frozen=True)
class Contribution:
    contribution_id:str
    problem_id:str
    author_id:str
    kind:ContributionKind
    content_hash:str
    status:ContributionStatus=ContributionStatus.PROPOSED
    parent_ids:tuple[str,...]=()
    verification_ref:str|None=None
    score:float=0.0
