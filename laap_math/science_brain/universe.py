from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class UniverseNode:
    node_id:str; kind:str; label:str; x:float; y:float; z:float; importance:float=0.0

class MathematicalUniverse:
    """Deterministic 3D projection of the research graph for WebGL/Three.js clients."""
    def project(self,nodes):
        result=[]
        n=max(1,len(nodes))
        for i,node in enumerate(nodes):
            angle=2*math.pi*i/n; radius=1.0+0.25*(i%5)
            result.append(UniverseNode(node["id"],node.get("kind","unknown"),node.get("label",node["id"]),
                radius*math.cos(angle),radius*math.sin(angle),0.35*math.sin(angle*3),float(node.get("importance",0))))
        return result
