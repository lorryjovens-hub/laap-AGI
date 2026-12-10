from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum

class ParticipantKind(StrEnum):
    HUMAN="human"
    AGENT="agent"
    TEAM="team"
    INSTITUTION="institution"

@dataclass(frozen=True)
class ResearchParticipant:
    participant_id: str
    display_name: str
    kind: ParticipantKind
    country_code: str|None=None
