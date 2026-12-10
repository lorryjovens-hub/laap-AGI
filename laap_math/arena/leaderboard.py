from __future__ import annotations
from dataclasses import dataclass
@dataclass(frozen=True)
class LeaderboardEntry:
    participant_id:str
    score:float
    verified_contributions:int
class Leaderboard:
    def rank(self, scores:dict[str,tuple[float,int]])->tuple[LeaderboardEntry,...]:
        return tuple(sorted((LeaderboardEntry(k,v[0],v[1]) for k,v in scores.items()),key=lambda x:(-x.score,-x.verified_contributions,x.participant_id)))
