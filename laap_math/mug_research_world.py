"""V1.8 bridge between canonical mathematics, formal evidence and the MUG."""
from __future__ import annotations
from dataclasses import dataclass
from .mug import MUGNode,MUGEdge,MUGNodeKind,MUGEdgeKind,MathematicalUniverseGraph
from .formal.theorem_graph import FormalTheoremGraph
from .formal.artifacts import ProofArtifactRegistry
from .formal.models import ProofStatus
from .mug_evidence import MUGEvidenceLink,EvidenceKind,EvidenceTrust
from .conjectures import ConjectureLifecycle

@dataclass(frozen=True)
class ResearchWorldState:
    node: MUGNode
    neighbors: tuple[MUGNode,...]
    edges: tuple[MUGEdge,...]
    evidence: tuple[MUGEvidenceLink,...]

class ResearchWorldProjector:
    """Projects formal declarations/artifacts into MUG without promoting truth implicitly."""
    def __init__(self, graph: MathematicalUniverseGraph):
        self.graph=graph
    def project_theorem_graph(self, theorem_graph: FormalTheoremGraph):
        for node in theorem_graph.nodes.values():
            d=node.declaration
            mug_id=f"theorem:{d.declaration_id}"
            self.graph.add_node(MUGNode(mug_id,MUGNodeKind.THEOREM,d.name,d.declaration_id,d.proof_status.value))
        for edge in theorem_graph.edges:
            if edge.source in theorem_graph.nodes and edge.target in theorem_graph.nodes:
                self.graph.add_edge(MUGEdge(f"theorem:{edge.source}",f"theorem:{edge.target}",MUGEdgeKind.DEPENDS_ON))
    def project_artifact(self, artifact):
        theorem_id=f"theorem:{artifact.declaration_id}"
        proof_id=f"proof:{artifact.artifact_id}"
        if theorem_id not in self.graph.nodes:
            self.graph.add_node(MUGNode(theorem_id,MUGNodeKind.THEOREM,artifact.theorem_statement,artifact.declaration_id,artifact.status))
        self.graph.add_node(MUGNode(proof_id,MUGNodeKind.PROOF,artifact.artifact_id,artifact.artifact_id,artifact.status))
        self.graph.add_edge(MUGEdge(theorem_id,proof_id,MUGEdgeKind.FORMALIZED_BY))
        if artifact.status=="kernel_verified":
            self.graph.nodes[theorem_id]=MUGNode(self.graph.nodes[theorem_id].node_id,self.graph.nodes[theorem_id].kind,self.graph.nodes[theorem_id].label,self.graph.nodes[theorem_id].canonical_id,ProofStatus.KERNEL_VERIFIED.value,self.graph.nodes[theorem_id].revision)

class MUGResearchWorld:
    def __init__(self, graph, evidence=()):
        self.graph=graph
        self.evidence=list(evidence)
        self.projector=ResearchWorldProjector(graph)
    def add_evidence(self, link):
        if link not in self.evidence: self.evidence.append(link)
    def state(self,node_id,depth=1,limit=100):
        if node_id not in self.graph.nodes: return None
        neighbors=self.graph.neighbors(node_id,depth,limit)
        ids={node_id}|{n.node_id for n in neighbors}
        edges=self.graph.edges_for(ids,limit*2)
        evidence=tuple(e for e in self.evidence if e.node_id in ids)
        return ResearchWorldState(self.graph.nodes[node_id],neighbors,edges,evidence)
    def proof_context(self,theorem_id,limit=100):
        node_id=theorem_id if theorem_id in self.graph.nodes else f"theorem:{theorem_id}"
        return self.state(node_id,1,limit)
    def conjecture_context(self,conjecture_id,limit=100):
        node_id=conjecture_id if conjecture_id in self.graph.nodes else f"conjecture:{conjecture_id}"
        return self.state(node_id,1,limit)
