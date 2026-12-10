from __future__ import annotations
import json
from typing import Any
from .models import ActionKind, ResearchAction

class ActionPlanner:
    """Strict parser: model text is never executable code."""
    def parse(self,text:str)->ResearchAction:
        raw=text.strip()
        if raw.startswith("```"):
            raw=raw.strip("`")
            if raw.startswith("json"): raw=raw[4:].strip()
        try: data=json.loads(raw)
        except json.JSONDecodeError:
            return ResearchAction(ActionKind.REFLECT,{"text":text},"unstructured model output")
        kind=str(data.get("action","REFLECT")).upper()
        try: ak=ActionKind(kind)
        except ValueError: ak=ActionKind.REFLECT
        args=data.get("arguments",{})
        if not isinstance(args,dict): args={}
        return ResearchAction(ak,args,str(data.get("rationale","")),str(data.get("action_id","")))

    def schema_hint(self)->dict[str,Any]:
        return {"action":[k.value for k in ActionKind],"arguments":"object","rationale":"string","action_id":"string"}
