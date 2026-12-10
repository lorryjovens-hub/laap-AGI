"""PostgreSQL sink for normalized production records."""
from __future__ import annotations
from datetime import datetime, timezone
import json

class PostgresProductionSink:
    def __init__(self, connection) -> None:
        self.connection = connection

    def put_source(self, source_id: str, uri: str, source_kind: str, license: str | None,
                   revision: str, parser_version: str) -> None:
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO math_source(source_id,uri,source_kind,license,revision,parser_version) "
                "VALUES (%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(source_id) DO UPDATE SET uri=EXCLUDED.uri, license=EXCLUDED.license, "
                "revision=EXCLUDED.revision, parser_version=EXCLUDED.parser_version, updated_at=now()",
                (source_id, uri, source_kind, license, revision, parser_version))
        self.connection.commit()

    def put_record(self, row: dict) -> None:
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO math_normalized_record(record_hash,source_id,external_id,record_type,canonical_id,payload,provenance_hash,observed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s,%s) ON CONFLICT(record_hash) DO NOTHING",
                (row["record_hash"], row["source_id"], row["external_id"], row["record_type"],
                 row["canonical_id"], json.dumps(row["payload"], ensure_ascii=False),
                 row["provenance_hash"], datetime.now(timezone.utc)))
        self.connection.commit()
