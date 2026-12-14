from laap_math.runtime.worker import LocalWorkerExecutor, WorkerCapability, WorkerKind
from laap_math.runtime.policy import SandboxPolicy


def test_worker_capability_defaults_to_network_off():
    capability = WorkerCapability("worker:1", WorkerKind.CPU)
    assert capability.network_enabled is False


def test_local_executor_rejects_network_capability():
    executor = LocalWorkerExecutor(lambda *_: {"ok": True})
    capability = WorkerCapability("worker:1", WorkerKind.CPU, network_enabled=True)
    try:
        executor.execute("job:1", {}, capability)
        assert False
    except PermissionError:
        pass


def test_sandbox_policy_rejects_production_mutation():
    try:
        SandboxPolicy(production_mutation=True).validate()
        assert False
    except ValueError:
        pass
