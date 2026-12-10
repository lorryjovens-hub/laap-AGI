"""Production mathematical graph persistence contracts and PostgreSQL implementation."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class GraphNode:
    canonical_id: str
    record_type: str
    name: str
    statement: str = ""
    status: str = "proposed"
    payload: dict[str, Any] | None = None

@dataclass(frozen=True)
class GraphEdge:
    source_id: str
    relation: str
    target_id: str
    confidence: float = 1.0
    provenance_hash: str = "laap"

class PostgresGraphStore:
    def __init__(self, connection) -> None:
        self.connection = connection

    def upsert_node(self, node: GraphNode) -> None:
        import json
        with self.connection.cursor() as cur:
            cur.execute("""INSERT INTO math_graph_node(canonical_id,record_type,name,statement,status,payload)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT(canonical_id) DO UPDATE SET record_type=EXCLUDED.record_type,
            name=EXCLUDED.name, statement=EXCLUDED.statement, status=EXCLUDED.status,
            payload=EXCLUDED.payload, updated_at=now()""",
            (node.canonical_id,node.record_type,node.name,node.statement,node.status,
             json.dumps(node.payload or {},ensure_ascii=False)))
        self.connection.commit()

    def upsert_edge(self, edge: GraphEdge) -> None:
        with self.connection.cursor() as cur:
            cur.execute("""INSERT INTO math_graph_edge(source_id,relation,target_id,confidence,provenance_hash)
            VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT(source_id,relation,target_id) DO UPDATE SET confidence=EXCLUDED.confidence,
            provenance_hash=EXCLUDED.provenance_hash, updated_at=now()""",
            (edge.source_id,edge.relation,edge.target_id,edge.confidence,edge.provenance_hash))
        self.connection.commit()

    def neighbors(self, canonical_id: str, relation: str | None = None) -> list[dict[str, Any]]:
        with self.connection.cursor() as cur:
            if relation:
                cur.execute("SELECT source_id,relation,target_id,confidence,provenance_hash FROM math_graph_edge WHERE source_id=%s AND relation=%s ORDER BY target_id",(canonical_id,relation))
            else:
                cur.execute("SELECT source_id,relation,target_id,confidence,provenance_hash FROM math_graph_edge WHERE source_id=%s OR target_id=%s ORDER BY relation,target_id",(canonical_id,canonical_id))
            return [dict(zip(("source_id","relation","target_id","confidence","provenance_hash"),row)) for row in cur.fetchall()]

    def record_conflict(self, canonical_id: str, conflict_type: str, details: dict[str, Any]) -> None:
        import json
        with self.connection.cursor() as cur:
            cur.execute("INSERT INTO math_graph_conflict(canonical_id,conflict_type,details) VALUES (%s,%s,%s::jsonb)",
                        (canonical_id,conflict_type,json.dumps(details,ensure_ascii=False)))
        self.connection.commit()
