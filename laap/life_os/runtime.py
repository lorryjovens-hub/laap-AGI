from .models import ActionRequest, BodyManifest, Event, LifeProcess, LifeState
from .registry import BodyRegistry
from .policy import PolicyEngine
from .world import WorldStore
from .memory import MemoryFabric
class CognitiveRuntime:
    def __init__(self,life,policy=None): self.life=life; self.bodies=BodyRegistry(); self.world=WorldStore(life.life_id); self.memory=MemoryFabric(); self.policy=policy or PolicyEngine(); self.events=[]; self._seq=0
    def emit(self,event_type,source,payload,**kwargs):
        self._seq+=1; e=Event(event_type,source,payload,self.life.life_id,sequence=self._seq,**kwargs); self.events.append(e); return e
    def bind_body(self,body):
        self.bodies.upsert(body)
        if body.body_id not in self.life.body_bindings: self.life.body_bindings.append(body.body_id)
    def start(self): self.life.transition(LifeState.ACTIVE); self.emit("life.started","runtime",{})
    def execute(self,action):
        if action.life_id!=self.life.life_id: raise ValueError("life_id mismatch")
        if action.body_id not in self.life.body_bindings: raise ValueError("body not bound")
        decision=self.policy.evaluate(action); self.emit("action.evaluated","policy",{"capability":action.capability,"allowed":decision.allowed,"reason":decision.reason})
        if not decision.allowed: return {"status":"denied","reason":decision.reason,"requires_human":decision.requires_human}
        result={"status":"accepted","body_id":action.body_id,"capability":action.capability,"arguments":action.arguments,"nonce":action.nonce}; self.emit("action.accepted","runtime",result); return result
