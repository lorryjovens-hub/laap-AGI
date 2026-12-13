from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: str


class MigrationRunner:
    """Explicit, monotonic schema migration registry."""

    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS mug_schema_migrations(
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self.db.commit()

    def applied(self) -> set[int]:
        return {int(r[0]) for r in self.db.execute(
            "SELECT version FROM mug_schema_migrations ORDER BY version"
        ).fetchall()}

    def upgrade(self) -> int:
        root = Path(__file__).parent
        migrations = [
            Migration(210, "research_control_plane", (root.parent / "research" / "schema_v210.sql").read_text()),
            Migration(211, "unified_runtime", (root / "schema_v211.sql").read_text()),
            Migration(212, "production_research_infrastructure", (root / "schema_v212.sql").read_text()),
        ]
        applied = self.applied()
        for migration in migrations:
            if migration.version in applied:
                continue
            self.db.executescript(migration.sql)
            self.db.execute(
                "INSERT INTO mug_schema_migrations(version,name) VALUES (?,?)",
                (migration.version, migration.name),
            )
            self.db.commit()
        return migrations[-1].version
