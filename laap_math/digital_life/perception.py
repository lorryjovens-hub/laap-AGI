from __future__ import annotations
from .models import SensorySignal

class PerceptionSystem:
    """Multimodal-style signal normalization for research environments."""
    def __init__(self): self.buffer=[]
    def ingest(self, signal:SensorySignal):
        self.buffer.append(signal)
        self.buffer=self.buffer[-1000:]
        return signal
    def salient(self, limit=20):
        return sorted(self.buffer,key=lambda x:(x.salience*x.confidence),reverse=True)[:limit]
    def snapshot(self):
        return {"signals":len(self.buffer),"salient":[x.__dict__ for x in self.salient(10)]}
