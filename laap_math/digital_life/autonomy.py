from __future__ import annotations
from .models import ActionIntent, LifeState

class AutonomyController:
    """Converts goals into bounded intents. External side effects always require explicit authorization."""
    SAFE_ACTIONS={"observe","remember","hypothesize","plan_research","request_experiment","request_proof","draft_paper"}
    def decide(self,state:LifeState, goal:str|None):
        if not goal: return None
        action="plan_research" if state.drives.curiosity >= .5 else "observe"
        risk=.1 if action in self.SAFE_ACTIONS else 1.
        return ActionIntent(f"intent:{state.cycle}",action,goal,
                            "maximize research progress while preserving evidence and safety gates",.7,risk,False)
