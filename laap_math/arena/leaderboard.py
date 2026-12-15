from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict
from .models import Contribution,ContributionStatus

@dataclass(frozen=True)
class LeaderboardEntry:
    participant_id:str
    score:float
    verified_contributions:int

class Leaderboard:
    """Evidence-weighted ranking; social activity never creates verification."""
    def rank(self,contributions:list[Contribution])->tuple[LeaderboardEntry,...]:
        score=defaultdict(float); verified=defaultdict(int)
        for c in contributions:
            if c.status is ContributionStatus.VERIFIED:
                verified[c.author_id]+=1
                score[c.author_id]+=10.0+max(0.0,c.score)
            elif c.status is ContributionStatus.REVIEWED:
                score[c.author_id]+=max(0.0,c.score)
        return tuple(sorted((LeaderboardEntry(k,score[k],verified[k]) for k in score),key=lambda x:(-x.score,-x.verified_contributions,x.participant_id)))
    def from_arena(self,arena)->tuple[LeaderboardEntry,...]:
        return self.rank(list(arena.contributions.values()))
