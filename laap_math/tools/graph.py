from __future__ import annotations
from .base import ToolContext, ToolResult

class GraphLookupTool:
    name="graph_lookup"; permission="graph:read"
    def __init__(self,graph): self.graph=graph
    async def execute(self,arguments,context:ToolContext)->ToolResult:
        entity_id=str(arguments.get("entity_id",""))
        if not entity_id: return ToolResult(self.name,False,error="entity_id is required")
        entity=self.graph.get_entity(entity_id)
        if entity is None: return ToolResult(self.name,True,{"entity":None,"edges":[]})
        edges=[e for e in self.graph.edges if e.source==entity_id or e.target==entity_id]
        return ToolResult(self.name,True,{"entity":entity,"edges":edges})
