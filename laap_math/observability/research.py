"""Provider-neutral research metrics."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from typing import Protocol

@dataclass(frozen=True)
class ResearchMetric:
    name:str; value:float; unit:str; tags:tuple[tuple[str,str],...]=()

class MetricSink(Protocol):
    def record(self,metric:ResearchMetric)->None: ...

class MemoryMetricSink:
    def __init__(self): self.metrics=[]
    def record(self,metric): self.metrics.append(metric)

class TimedOperation:
    def __init__(self,sink,name,tags=None): self.sink=sink; self.name=name; self.tags=tags or {}
    def __enter__(self): self.started=perf_counter(); return self
    def __exit__(self,exc_type,exc,tb):
        self.sink.record(ResearchMetric(self.name,perf_counter()-self.started,"seconds",tuple(sorted(self.tags.items())))); return False
