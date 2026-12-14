from laap.scientific_runtime.execution import ScientificExecutionFabric,DeterministicExecutor,ExecutionKind,ExecutionRequest
def test_execution_fabric_enforces_safe_deterministic_boundary():
    f=ScientificExecutionFabric({ExecutionKind.SIMULATION:DeterministicExecutor()})
    a=f.execute(ExecutionRequest("task:1",ExecutionKind.SIMULATION,{"seed":42}))
    assert a.status=="completed" and a.digest
def test_execution_fabric_rejects_network():
    f=ScientificExecutionFabric({ExecutionKind.PROOF:DeterministicExecutor()})
    try: f.execute(ExecutionRequest("task:1",ExecutionKind.PROOF,network_enabled=True))
    except ValueError: pass
    else: assert False
