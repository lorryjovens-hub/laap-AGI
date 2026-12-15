from __future__ import annotations
from dataclasses import dataclass
from .models import MathModelSpec

class MathModelRegistry:
    def __init__(self) -> None:
        self._models: dict[str, MathModelSpec] = {}
    def register(self, spec: MathModelSpec) -> None:
        if not spec.model_id.strip(): raise ValueError("model_id is required")
        if spec.model_id in self._models: raise ValueError(f"model already registered: {spec.model_id}")
        self._models[spec.model_id]=spec
    def get(self, model_id: str) -> MathModelSpec:
        return self._models[model_id]
    def list(self) -> tuple[MathModelSpec,...]:
        return tuple(self._models[k] for k in sorted(self._models))
    def compatible(self, task_type, formal_system=None) -> tuple[MathModelSpec,...]:
        out=[]
        for spec in self._models.values():
            cap=spec.capability
            if task_type not in cap.task_types: continue
            if formal_system and cap.formal_systems and formal_system not in cap.formal_systems: continue
            out.append(spec)
        return tuple(sorted(out,key=lambda x:(x.cost_class,x.model_id)))
