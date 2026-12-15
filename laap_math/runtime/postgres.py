from __future__ import annotations

from typing import Protocol


class PostgresResearchRepository(Protocol):
    """Future PostgreSQL adapter contract.

    Kept dependency-free so the local MUG runtime remains installable without
    a database driver. A concrete psycopg/asyncpg implementation can satisfy
    this protocol without changing domain services.
    """

    def initialize(self) -> None: ...
    def close(self) -> None: ...
