"""PostgreSQL adapter; psycopg is an optional production dependency."""
from __future__ import annotations
from typing import Iterable
from ...models import MathEdge, MathEntity

class PostgresRepository:
    def __init__(self, dsn: str):
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("Install laap[postgres] to use PostgresRepository") from exc
        self._psycopg = psycopg
        self.dsn = dsn

    def put_entity(self, entity: MathEntity) -> None:
        with self._psycopg.connect(self.dsn) as conn:
            conn.execute("""INSERT INTO math_entity (id, entity_type, name, statement, status, metadata, source_ids)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name, statement=EXCLUDED.statement,
                status=EXCLUDED.status, metadata=EXCLUDED.metadata, source_ids=EXCLUDED.source_ids,
                updated_at=now()""", (entity.id, entity.entity_type.value, entity.name, entity.statement,
                entity.status.value, self._json(entity.metadata), self._json(entity.source_ids)))

    def get_entity(self, entity_id: str) -> MathEntity | None:
        with self._psycopg.connect(self.dsn) as conn:
            row = conn.execute("SELECT id,entity_type,name,statement,status,metadata,source_ids FROM math_entity WHERE id=%s", (entity_id,)).fetchone()
        if not row: return None
        return MathEntity(id=row[0], entity_type=row[1], name=row[2], statement=row[3], status=row[4], metadata=row[5], source_ids=row[6])

    def iter_entities(self) -> Iterable[MathEntity]:
        with self._psycopg.connect(self.dsn) as conn:
            rows = conn.execute("SELECT id,entity_type,name,statement,status,metadata,source_ids FROM math_entity ORDER BY id").fetchall()
        return [MathEntity(id=r[0], entity_type=r[1], name=r[2], statement=r[3], status=r[4], metadata=r[5], source_ids=r[6]) for r in rows]

    def put_edge(self, edge: MathEdge) -> None:
        with self._psycopg.connect(self.dsn) as conn:
            conn.execute("""INSERT INTO math_edge(source_id,relation,target_id,confidence,provenance)
                VALUES (%s,%s,%s,%s,%s) ON CONFLICT (source_id,relation,target_id)
                DO UPDATE SET confidence=EXCLUDED.confidence, provenance=EXCLUDED.provenance""",
                (edge.source, edge.relation, edge.target, edge.confidence, edge.provenance))

    def outgoing(self, entity_id: str, relation: str | None = None) -> Iterable[MathEdge]:
        with self._psycopg.connect(self.dsn) as conn:
            if relation is None:
                rows=conn.execute("SELECT source_id,relation,target_id,confidence,provenance FROM math_edge WHERE source_id=%s", (entity_id,)).fetchall()
            else:
                rows=conn.execute("SELECT source_id,relation,target_id,confidence,provenance FROM math_edge WHERE source_id=%s AND relation=%s", (entity_id,relation)).fetchall()
        return [MathEdge(source=r[0], relation=r[1], target=r[2], confidence=r[3], provenance=r[4]) for r in rows]

    @staticmethod
    def _json(value):
        import json
        return json.dumps(value)
