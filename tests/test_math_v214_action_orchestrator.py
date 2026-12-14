from laap_math.runtime.action_orchestrator import ResearchActionOrchestrator
from laap_math.runtime.jobs import ResearchJobQueue
from laap_math.runtime.repository import SQLiteResearchRepository

def test_action_orchestrator_executes_queued_action(tmp_path):
    repo=SQLiteResearchRepository(str(tmp_path/"research.db")); repo.initialize()
    queue=ResearchJobQueue(repo.db); events=[]
    orchestrator=ResearchActionOrchestrator(queue,lambda *a,**k: events.append(a))
    job=queue.enqueue("node:n1:benchmark",{"node_id":"n1","action":"benchmark"},"k1")
    result=orchestrator.execute_next()
    assert result and result.status=="rejected"
    assert queue.get(job.job_id).status.value in {"queued","dead_letter"}
    assert result.evidence["sandbox"]["network_enabled"] is False
    assert any(x[0]=="research.evidence.rejected" for x in events)

def test_action_orchestrator_rejects_unknown_action(tmp_path):
    repo=SQLiteResearchRepository(str(tmp_path/"research.db")); repo.initialize()
    queue=ResearchJobQueue(repo.db)
    orchestrator=ResearchActionOrchestrator(queue,lambda *a,**k: None)
    queue.enqueue("node:n1:unknown",{"node_id":"n1","action":"unknown"},"k2")
    result=orchestrator.execute_next()
    assert result and result.status in {"failed","dead_letter"}
