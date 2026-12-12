from dataclasses import asdict
from .models import WorldEntity, WorldState
class WorldStore:
    def __init__(self, world_id="global"): self.state=WorldState(world_id=world_id)
    def upsert_entity(self, entity): self.state.entities[entity.entity_id]=entity; self.state.version+=1
    def observe(self, observation): self.state.observations.append(dict(observation)); self.state.version+=1; return self.state.version
    def add_belief(self, belief): self.state.beliefs.append(dict(belief)); self.state.version+=1; return self.state.version
    def snapshot(self):
        d=asdict(self.state); d["entities"]={k:asdict(v) for k,v in self.state.entities.items()}; return d
