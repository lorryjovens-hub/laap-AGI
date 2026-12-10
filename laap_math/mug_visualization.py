from __future__ import annotations
from dataclasses import asdict,dataclass
from .mug import MathematicalUniverseGraph

@dataclass(frozen=True)
class MUGTile:
    center:str; depth:int; nodes:tuple[dict,...]; edges:tuple[dict,...]

def build_mug_tile(graph,center,depth=1,limit=200):
    if center not in graph.nodes: raise ValueError("center node not found")
    if depth<0 or depth>3: raise ValueError("depth must be between 0 and 3")
    ns=graph.neighbors(center,depth,limit); ids={center,*(n.node_id for n in ns)}
    return MUGTile(center,depth,tuple(asdict(graph.nodes[n]) for n in sorted(ids)),tuple(asdict(e) for e in graph.edges_for(ids,limit*3)))
