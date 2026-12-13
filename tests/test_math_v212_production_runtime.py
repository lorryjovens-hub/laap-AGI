import sqlite3
from pathlib import Path

from laap_math.runtime.migrations import MigrationRunner
from laap_math.runtime.jobs import ResearchJobQueue, JobStatus
from laap_math.runtime.artifacts import ContentAddressedArtifactStore
from laap_math.runtime.security import ResearchAuthorizer, ResearchIdentity, ResearchRole, AuthorizationError


def db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    MigrationRunner(conn).upgrade()
    return conn


def test_migrations_are_explicit_and_idempotent():
    conn = db()
    assert [r[0] for r in conn.execute("SELECT version FROM mug_schema_migrations ORDER BY version")] == [210, 211, 212]
    assert MigrationRunner(conn).upgrade() == 212
    assert conn.execute("SELECT COUNT(*) FROM mug_schema_migrations").fetchone()[0] == 3


def test_job_idempotency_and_retry():
    queue = ResearchJobQueue(db())
    first = queue.enqueue("exp:1", {"seed": 11}, "idem:1")
    same = queue.enqueue("exp:1", {"seed": 11}, "idem:1")
    assert first.job_id == same.job_id
    claimed = queue.claim("worker:a")
    assert claimed and claimed.status == JobStatus.RUNNING
    failed = queue.fail(claimed.job_id, "worker error")
    assert failed.status == JobStatus.QUEUED


def test_content_addressed_artifact_is_stable(tmp_path):
    conn = db()
    store = ContentAddressedArtifactStore(conn, str(tmp_path))
    a = store.put_bytes(b"evidence", {"experiment_id": "exp:1"}, "application/octet-stream")
    b = store.put_bytes(b"evidence", {"experiment_id": "exp:1"}, "application/octet-stream")
    assert a.content_sha256 == b.content_sha256
    assert a.artifact_id == b.artifact_id
    assert Path(a.storage_uri).exists()


def test_research_role_is_capability_gated():
    auth = ResearchAuthorizer()
    auth.require(ResearchIdentity("r:1", ResearchRole.RESEARCHER), "execute")
    try:
        auth.require(ResearchIdentity("v:1", ResearchRole.VIEWER), "execute")
        assert False
    except AuthorizationError:
        pass
