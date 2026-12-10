from __future__ import annotations
from dataclasses import dataclass
from .models import ResearchParticipant,ResearchProblem,Contribution,ParticipantKind,ProblemStatus,ContributionStatus

@dataclass
class GlobalResearchArena:
    participants:dict[str,ResearchParticipant]
    problems:dict[str,ResearchProblem]
    contributions:dict[str,Contribution]
    def __init__(self):
        self.participants={}; self.problems={}; self.contributions={}
    def register_participant(self,p:ResearchParticipant)->None:
        if not p.participant_id: raise ValueError("participant_id required")
        if p.participant_id in self.participants: raise ValueError("participant already exists")
        self.participants[p.participant_id]=p
    def publish_problem(self,p:ResearchProblem)->None:
        if not p.problem_id or not p.title: raise ValueError("problem identity/title required")
        if p.problem_id in self.problems: raise ValueError("problem already exists")
        if p.bounty_cents<0 or not 0<=p.difficulty<=1: raise ValueError("invalid bounty or difficulty")
        self.problems[p.problem_id]=p
    def activate(self,problem_id:str)->ResearchProblem:
        p=self.problems[problem_id]
        if p.status not in (ProblemStatus.OPEN,ProblemStatus.ACTIVE): raise ValueError("problem cannot be activated")
        q=ResearchProblem(**{**p.__dict__,"status":ProblemStatus.ACTIVE}); self.problems[problem_id]=q; return q
    def submit(self,c:Contribution)->None:
        if c.problem_id not in self.problems: raise KeyError("unknown problem")
        if c.author_id not in self.participants: raise KeyError("unknown participant")
        if c.contribution_id in self.contributions: raise ValueError("contribution already exists")
        self.contributions[c.contribution_id]=c
    def verify_contribution(self,contribution_id:str,verification_ref:str,score:float=0.0)->Contribution:
        c=self.contributions[contribution_id]
        if not verification_ref: raise ValueError("verification_ref required")
        q=Contribution(**{**c.__dict__,"status":ContributionStatus.VERIFIED,"verification_ref":verification_ref,"score":score})
        self.contributions[contribution_id]=q; return q
    def problem_contributions(self,problem_id:str)->tuple[Contribution,...]:
        return tuple(c for c in self.contributions.values() if c.problem_id==problem_id)
