from __future__ import annotations
from .models import DriveState, LifeState

class HomeostasisController:
    """Maintains bounded internal variables; this is an engineering control loop, not a claim of biological consciousness."""
    def regulate(self,state:LifeState,signals):
        novelty=min(1.,sum(s.salience for s in signals[:10])/10)
        coherence=1.0 if signals else max(0.,state.drives.coherence-.03)
        progress=min(1.,state.drives.progress + .01*len(signals))
        energy=max(0.,state.energy - .01*len(signals))
        drives=DriveState(curiosity=.45+.4*novelty,coherence=coherence,safety=state.integrity,
                          progress=progress,novelty=novelty).clamp()
        return LifeState(state.phase,energy,state.arousal,state.integrity,drives,state.active_goal,state.last_action,state.cycle)
