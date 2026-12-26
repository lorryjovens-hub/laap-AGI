from laap_math.runtime.jobs import JobStatus, ResearchJobQueue
from laap_math.runtime.repository import SQLiteResearchRepository
from laap_math.runtime.migrations import MigrationRunner
from laap_math.runtime.action_orchestrator import ResearchActionOrchestrator


def test_migrations_reach_214_and_create_evidence_table(tmp_path):
    repo = SQLiteResearchRepository(str(tmp_path / "mug.db"))
    repo.initialize()
    version = MigrationRunner(repo.db).upgrade()
    assert version == 214
    tables = {
        row[0]
        for row in repo.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert "mug_capability_snapshots" in tables
    assert "mug_research_provenance" in tables
    assert "mug_evidence_decisions" in tables


def test_targeted_claim_never_claims_another_job(tmp_path):
    repo = SQLiteResearchRepository(str(tmp_path / "mug.db"))
    repo.initialize()
    queue = ResearchJobQueue(repo.db)
    first = queue.enqueue("e1", {"action": "explore", "node_id": "n1"}, "k1")
    second = queue.enqueue("e2", {"action": "explore", "node_id": "n2"}, "k2")
    claimed = queue.claim("worker", job_id=second.job_id)
    assert claimed and claimed.job_id == second.job_id
    assert queue.get(first.job_id).status == JobStatus.QUEUED


def test_domain_execution_rejects_pending_evidence_without_succeeding(tmp_path):
    repo = SQLiteResearchRepository(str(tmp_path / "mug.db"))
    repo.initialize()
    queue = ResearchJobQueue(repo.db)
    events = []
    orchestrator = ResearchActionOrchestrator(queue, lambda *a, **k: events.append(a))
    job = queue.enqueue("e1", {"action": "benchmark", "node_id": "n1"}, "k1")
    result = __import__("asyncio").run(orchestrator.execute_domain_job(job.job_id))
    assert result and result.status == "rejected"
    assert queue.get(job.job_id).status != JobStatus.SUCCEEDED
    assert any(event[0] == "research.evidence.rejected" for event in events)
