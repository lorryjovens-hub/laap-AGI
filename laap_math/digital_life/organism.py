from __future__ import annotations
import uuid
from .models import *
from .perception import PerceptionSystem
from .homeostasis import HomeostasisController
from .world_model import ResearchWorldModel
from .autonomy import AutonomyController
from .cognition import SelfModel, AttentionSystem, ReflectionEngine
from .goals import GoalHierarchy
from .runtime import LifeRuntime
from ..cognitive_kernel import CognitiveKernel

class DigitalResearchLife:
    """An engineered research organism: perception → world model → homeostasis → deliberation → bounded action → learning."""
    def __init__(self,life_id):
        self.life_id=life_id; self.perception=PerceptionSystem(); self.homeostasis=HomeostasisController()
        self.world=ResearchWorldModel(); self.autonomy=AutonomyController()
        self.state=LifeState(); self.events=[]
        self.self_model=SelfModel(identity=life_id,capabilities={"observe","remember","hypothesize","plan_research"},limitations={"no_direct_production_mutation"})
        self.attention=AttentionSystem(); self.reflection=ReflectionEngine(); self.goals=GoalHierarchy(); self.runtime=LifeRuntime(); self.cognitive_kernel=CognitiveKernel()
    def ingest(self,signal:SensorySignal):
        self.perception.ingest(signal); self.world.observe(signal)
        self.attention.select(self.perception.salient(), goal_relevance=.7)
        self.state=self.homeostasis.regulate(self.state,self.perception.salient())
        self.state=LifeState(LifePhase.INTERPRET,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,self.state.active_goal,self.state.last_action,self.state.cycle+1)
        self._event("perception",{"signal_id":signal.signal_id})
        return self.state
    def add_goal(self,goal):
        self.goals.add(goal); return goal
    def set_goal(self,goal):
        self.state=LifeState(self.state.phase,self.state.energy,self.state.arousal,self.state.integrity,
                             self.state.drives,goal,self.state.last_action,self.state.cycle)
        self.self_model.current_intent=goal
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
    def reflect(self):
        return self.reflection.reflect(self.events,self.world.snapshot(),self.state)

    def cognitive_cycle(self):
        return self.cognitive_kernel.cycle(self)

    def step(self):
        intent=self.deliberate()
        self.state=LifeState(LifePhase.ACT if intent else LifePhase.WAKE,self.state.energy,self.state.arousal,self.state.integrity,self.state.drives,self.state.active_goal,intent.action if intent else self.state.last_action,self.state.cycle)
        self._event("cycle",{"intent":intent.__dict__ if intent else None,"reflection":self.reflect()})
        return intent

    def _event(self,kind,payload):
        self.events.append(LifeEvent(f"life:{uuid.uuid4().hex}",self.state.phase,kind,payload))
        self.events=self.events[-2000:]
    def status(self):
        return {"life_id":self.life_id,"state":self.state.__dict__,"perception":self.perception.snapshot(),
                "world":self.world.snapshot(),"self_model":self.self_model.snapshot(),"goals":self.goals.snapshot(),"reflection":self.reflect(),"recent_events":[e.__dict__ for e in self.events[-20:]]}
