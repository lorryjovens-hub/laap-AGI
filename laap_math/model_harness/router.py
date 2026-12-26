from __future__ import annotations
from .models import MathModelSpec, MathTaskType, ModelRequest
from .registry import MathModelRegistry

class MathModelRouter:
    def __init__(self, registry: MathModelRegistry) -> None: self.registry=registry
    def select(self, request: ModelRequest, preferred: str|None=None) -> MathModelSpec:
        candidates=self.registry.compatible(request.task_type,request.formal_system)
        if not candidates: raise LookupError(f"no compatible math model for {request.task_type.value}")
        if preferred:
            for model in candidates:
                if model.model_id==preferred: return model
        return candidates[0]
