from laap.scientific_runtime import ScientificExecutionFabric,DeterministicExecutor,ExecutionKind,ResearchWorkerFabric
class Job:
    def __init__(self):
        self.job_id="job:1"; self.payload={"action":"benchmark","domain":"ai","seed":7}
def test_worker_fabric_maps_job_to_typed_execution():
    f=ScientificExecutionFabric({ExecutionKind.BENCHMARK:DeterministicExecutor()})
    result=ResearchWorkerFabric(None,f).execute_job(Job(),"worker:1")
    assert result.execution.status=="completed"
    assert result.evidence["artifact_digest"]==result.execution.digest
