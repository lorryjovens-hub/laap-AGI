from .models import BodyManifest
class BodyRegistry:
    def __init__(self): self._bodies={}
    def register(self, body):
        if body.body_id in self._bodies: raise ValueError(f"body already registered: {body.body_id}")
        self._bodies[body.body_id]=body; return body
    def upsert(self, body): self._bodies[body.body_id]=body; return body
    def get(self, body_id): return self._bodies[body_id]
    def list(self): return list(self._bodies.values())
    def find_capability(self, capability): return [b for b in self._bodies.values() if capability in b.capabilities]
