from __future__ import annotations
from dataclasses import dataclass
from .models import ResearchParticipant

@dataclass
class GlobalResearchArena:
    participants: dict[str,ResearchParticipant]
    def __init__(self): self.participants={}
    def register_participant(self,p:ResearchParticipant)->None:
        if p.participant_id in self.participants: raise ValueError("participant already exists")
        self.participants[p.participant_id]=p
