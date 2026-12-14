from __future__ import annotations
from .models import LifePhase
class LifeRuntime:
    """Deterministic lifecycle transition policy."""
    transitions={
      LifePhase.WAKE:LifePhase.PERCEIVE, LifePhase.PERCEIVE:LifePhase.INTERPRET,
      LifePhase.INTERPRET:LifePhase.DELIBERATE, LifePhase.DELIBERATE:LifePhase.ACT,
      LifePhase.ACT:LifePhase.LEARN, LifePhase.LEARN:LifePhase.WAKE,
      LifePhase.REST:LifePhase.WAKE, LifePhase.SAFE:LifePhase.WAKE}
    def next(self,phase): return self.transitions.get(phase,LifePhase.SAFE)
