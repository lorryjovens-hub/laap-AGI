from laap_math.api.app import create_app
from laap_math.research_execution import MemoryResearchStore,ResearchExecutionService

class S:
    graph=object(); memory=None
    def entity(self,x): return {"id":x}

def test_v15_routes():
    app=create_app(S(),execution=ResearchExecutionService(MemoryResearchStore()))
    paths={r.path for r in app.routes}
    assert "/api/v1/research/sessions" in paths
    assert "/api/v1/research/sessions/{session_id}/jobs" in paths
