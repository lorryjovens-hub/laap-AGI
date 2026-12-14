from __future__ import annotations
import uuid
from .models import *
from .perception import PerceptionSystem
from .homeostasis import HomeostasisController
from .world_model import ResearchWorldModel
from .autonomy import AutonomyController

class DigitalResearchLife:
    """An engineered research organism: perception → world model → homeostasis → deliberation → bounded action → learning."""
    def __init__(self,life_id):
        self.life_id=life_id; self.perception=PerceptionSystem(); self.homeostasis=HomeostasisController()
        self.world=ResearchWorldModel(); self.autonomy=AutonomyController()
        self.state=LifeState(); self.events=[]
    def ingest(self,signal:SensorySignal):
        self.perception.ingest(signal); self.world.observe(signal)
        self.state=self.homeostasis.regulate(self.state,self.perception.salient())
        self.state=LifeState(LifePhase.INTERPRET,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,self.state.active_goal,self.state.last_action,self.state.cycle+1)
        self._event("perception",{"signal_id":signal.signal_id})
        return self.state
    def set_goal(self,goal):
        self.state=LifeState(self.state.phase,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,goal,self.state.last_action,self.state.cycle)
    def deliberate(self):
        self.state=LifeState(LifePhase.DELIBERATE,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,self.state.active_goal,self.state.last_action,self.state.cycle)
        intent=self.autonomy.decide(self.state,self.state.active_goal)
        self._event("deliberation",{"intent":intent.__dict__ if intent else None})
        return intent
    def learn(self,content):
        self.world.update_belief(content["key"],content.get("value"),content.get("confidence",.5))
        self.state=LifeState(LifePhase.LEARN,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,self.state.active_goal,self.state.last_action,self.state.cycle)
        self._event("learning",content)
    def _event(self,kind,payload):
        self.events.append(LifeEvent(f"life:{uuid.uuid4().hex}",self.state.phase,kind,payload))
        self.events=self.events[-2000:]
    def status(self):
        return {"life_id":self.life_id,"state":self.state.__dict__,"perception":self.perception.snapshot(),
                "world":self.world.snapshot(),"recent_events":[e.__dict__ for e in self.events[-20:]]}
