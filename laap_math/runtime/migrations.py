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
            Migration(213, "capability_memory", V213CapabilityMemory.sql),
            Migration(214, "evidence_verification_gate", (root / "schema_v214.sql").read_text()),
            Migration(215, "evidence_capability_core", (root / "schema_v215.sql").read_text()),
            Migration(216, "scholar_publication_ecosystem", (root / "schema_v216.sql").read_text()),
            Migration(217, "scientific_cognition_core", (root / "schema_v217.sql").read_text()),
            Migration(218, "digital_research_life", (root / "schema_v218.sql").read_text()),
            Migration(219, "persistent_life_cognition", (root / "schema_v219.sql").read_text()),
            Migration(220, "cognitive_runtime_event_sourcing", (root / "schema_v220.sql").read_text()),
            Migration(221, "multimodal_output", (root / "schema_v221.sql").read_text()),
            Migration(222, "multidisciplinary_exploration", (root / "schema_v222.sql").read_text()),
            Migration(223, "realtime_media_fabric", (root / "schema_v223.sql").read_text()),
            Migration(224, "scientific_discovery_runtime", (root / "schema_v224.sql").read_text()),
            Migration(225, "scientific_discovery_dispatch", (root / "schema_v225.sql").read_text()),
            Migration(226, "scientific_execution_fabric", (root / "schema_v226.sql").read_text()),
            Migration(227, "end_to_end_discovery_cycles", (root / "schema_v227.sql").read_text()),
            Migration(228, "scientific_learning_events", (root / "schema_v228.sql").read_text()),
            Migration(229, "scientific_learning_recursive_discovery", (root / "schema_v229.sql").read_text()),
            Migration(230, "digital_life_scientific_discovery", (root / "schema_v230.sql").read_text()),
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


class V213CapabilityMemory:
    """V2.13.6 migration: durable capability/provenance memory."""
    version = 213
    sql = """
    CREATE TABLE IF NOT EXISTS mug_capability_snapshots (
        snapshot_id TEXT PRIMARY KEY,
        node_id TEXT,
        benchmark_id TEXT NOT NULL,
        metric TEXT NOT NULL,
        baseline_score REAL NOT NULL,
        candidate_score REAL NOT NULL,
        absolute_delta REAL NOT NULL,
        relative_delta REAL NOT NULL,
        confidence REAL NOT NULL,
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        trace_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX IF NOT EXISTS idx_mug_capability_node_created
    ON mug_capability_snapshots(node_id, created_at);
    CREATE INDEX IF NOT EXISTS idx_mug_capability_benchmark
    ON mug_capability_snapshots(benchmark_id, created_at);
    CREATE TABLE IF NOT EXISTS mug_research_provenance (
        provenance_id TEXT PRIMARY KEY,
        node_id TEXT,
        stage TEXT NOT NULL,
        subject_id TEXT NOT NULL,
        event_id TEXT,
        trace_id TEXT,
        artifact_id TEXT,
        evidence_digest TEXT,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX IF NOT EXISTS idx_mug_provenance_node_created
    ON mug_research_provenance(node_id, created_at);
    """
