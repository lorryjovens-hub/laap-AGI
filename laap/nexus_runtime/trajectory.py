from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from threading import RLock
from typing import Any

from .models import CognitiveTrajectoryRecord, TrajectoryStage


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


class SQLiteTrajectoryStore:
    """Append-only, hash-chained cognitive trajectory log.

    The log stores normalized semantic records only. Raw media and secrets must
    remain in their dedicated stores and be referenced by opaque identifiers.
    """

    def __init__(self, database: str | Path):
        self.database = str(database)
        self._lock = RLock()
        self._connection = sqlite3.connect(self.database, check_same_thread=False)
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.execute("PRAGMA synchronous=FULL")
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS cognitive_trajectory (
                trajectory_id TEXT NOT NULL,
                sequence INTEGER NOT NULL,
                stage TEXT NOT NULL,
                occurred_at REAL NOT NULL,
                correlation_id TEXT NOT NULL,
                world_version INTEGER NOT NULL,
                payload_json TEXT NOT NULL,
                provenance_json TEXT NOT NULL,
                previous_digest TEXT,
                digest TEXT NOT NULL,
                PRIMARY KEY (trajectory_id, sequence),
                UNIQUE (trajectory_id, digest)
            )
            """
        )
        self._connection.commit()

    def append(
        self,
        *,
        trajectory_id: str,
        stage: TrajectoryStage,
        occurred_at: float,
        correlation_id: str,
        world_version: int,
        payload: dict[str, Any] | None = None,
        provenance: dict[str, Any] | None = None,
    ) -> CognitiveTrajectoryRecord:
        if not trajectory_id or not correlation_id:
            raise ValueError("trajectory_id and correlation_id are required")
        if occurred_at < 0 or world_version < 0:
            raise ValueError("timestamps and world versions must be non-negative")
        payload_json = _canonical_json(payload or {})
        provenance_json = _canonical_json(provenance or {})
        with self._lock:
            cursor = self._connection.cursor()
            cursor.execute("BEGIN IMMEDIATE")
            try:
                row = cursor.execute(
                    "SELECT sequence, digest FROM cognitive_trajectory "
                    "WHERE trajectory_id=? ORDER BY sequence DESC LIMIT 1",
                    (trajectory_id,),
                ).fetchone()
                sequence = (int(row[0]) + 1) if row else 1
                previous_digest = str(row[1]) if row else None
                material = {
                    "trajectory_id": trajectory_id,
                    "sequence": sequence,
                    "stage": stage.value,
                    "occurred_at": float(occurred_at),
                    "correlation_id": correlation_id,
                    "world_version": int(world_version),
                    "payload": json.loads(payload_json),
                    "provenance": json.loads(provenance_json),
                    "previous_digest": previous_digest,
                }
                digest = hashlib.sha256(_canonical_json(material).encode("utf-8")).hexdigest()
                cursor.execute(
                    """
                    INSERT INTO cognitive_trajectory
                    (trajectory_id, sequence, stage, occurred_at, correlation_id,
                     world_version, payload_json, provenance_json, previous_digest, digest)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        trajectory_id, sequence, stage.value, float(occurred_at),
                        correlation_id, int(world_version), payload_json,
                        provenance_json, previous_digest, digest,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return CognitiveTrajectoryRecord(
            trajectory_id=trajectory_id,
            sequence=sequence,
            stage=stage,
            occurred_at=float(occurred_at),
            correlation_id=correlation_id,
            world_version=int(world_version),
            payload=json.loads(payload_json),
            provenance=json.loads(provenance_json),
            previous_digest=previous_digest,
            digest=digest,
        )

    def list_records(self, trajectory_id: str) -> tuple[CognitiveTrajectoryRecord, ...]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT trajectory_id, sequence, stage, occurred_at, correlation_id,
                       world_version, payload_json, provenance_json, previous_digest, digest
                FROM cognitive_trajectory WHERE trajectory_id=? ORDER BY sequence
                """,
                (trajectory_id,),
            ).fetchall()
        return tuple(
            CognitiveTrajectoryRecord(
                trajectory_id=row[0],
                sequence=int(row[1]),
                stage=TrajectoryStage(row[2]),
                occurred_at=float(row[3]),
                correlation_id=row[4],
                world_version=int(row[5]),
                payload=json.loads(row[6]),
                provenance=json.loads(row[7]),
                previous_digest=row[8],
                digest=row[9],
            )
            for row in rows
        )

    def verify_chain(self, trajectory_id: str) -> bool:
        records = self.list_records(trajectory_id)
        previous_digest = None
        for expected_sequence, record in enumerate(records, start=1):
            if record.sequence != expected_sequence or record.previous_digest != previous_digest:
                return False
            material = {
                "trajectory_id": record.trajectory_id,
                "sequence": record.sequence,
                "stage": record.stage.value,
                "occurred_at": record.occurred_at,
                "correlation_id": record.correlation_id,
                "world_version": record.world_version,
                "payload": dict(record.payload),
                "provenance": dict(record.provenance),
                "previous_digest": record.previous_digest,
            }
            expected = hashlib.sha256(_canonical_json(material).encode("utf-8")).hexdigest()
            if expected != record.digest:
                return False
            previous_digest = record.digest
        return True

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> "SQLiteTrajectoryStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
