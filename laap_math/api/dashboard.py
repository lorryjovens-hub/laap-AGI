from __future__ import annotations
from typing import Any

def dashboard_snapshot(graph, memory=None)->dict[str,Any]:
    entities=list(graph.entities.values())
    counts={}
    statuses={}
    for e in entities:
        counts[e.type.value]=counts.get(e.type.value,0)+1
        statuses[e.status.value]=statuses.get(e.status.value,0)+1
    return {
        "entities":{"total":len(entities),"by_type":counts,"by_status":statuses},
        "edges":len(graph.edges),
        "memory_items":len(memory.list()) if memory else 0,
    }
