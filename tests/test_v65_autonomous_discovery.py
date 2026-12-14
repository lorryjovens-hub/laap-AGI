from laap.scientific_runtime import AutonomousScientificScheduler, CallableScientificExecutor, ExecutionKind, ExecutionRequest

def test_scheduler_stops_when_queue_is_empty():
    class EmptyJobs:
        def claim(self, worker_id): return None
    class Store:
        jobs = EmptyJobs()
    result = AutonomousScientificScheduler(Store()).dispatch_once()
    assert result.status == "idle"
    assert result.job_id is None

def test_scheduler_dispatches_through_store_execution_boundary():
    calls = []
    class Jobs:
        def claim(self, worker_id):
            return type("Job", (), {"job_id": "job:1"})()
    class Store:
        jobs = Jobs()
        def execute_scientific_job(self, job_id, worker_id):
            calls.append((job_id, worker_id))
            return {"status": "accepted"}
    result = AutonomousScientificScheduler(Store()).dispatch_once("worker:test")
    assert result.status == "accepted"
    assert calls == [("job:1", "worker:test")]

def test_production_executor_rejects_network():
    executor = CallableScientificExecutor(ExecutionKind.SIMULATION, lambda _: {"status":"verified"})
    try:
        executor.execute(ExecutionRequest("t", ExecutionKind.SIMULATION, {}, network_enabled=True))
    except ValueError:
        return
    raise AssertionError("network-enabled scientific execution must be rejected")
