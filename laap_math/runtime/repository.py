from __future__ import annotations

from pathlib import Path
from typing import Protocol
import sqlite3


class ResearchRepository(Protocol):
    """Persistence boundary for the MUG control plane.

    Implementations must provide transactional semantics. PostgreSQL can be
    added without changing research-domain services.
    """
    db: sqlite3.Connection

    def initialize(self) -> None: ...


class SQLiteResearchRepository:
    def __init__(self, path: str = "data/mug_research.db"):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.row_factory = sqlite3.Row

    def initialize(self) -> None:
        from .migrations import MigrationRunner
        MigrationRunner(self.db).upgrade()
