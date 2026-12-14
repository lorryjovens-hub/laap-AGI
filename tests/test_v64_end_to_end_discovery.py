from laap.scientific_runtime import (
    ExecutionKind, ScientificExecutionFabric, DeterministicExecutor,
    ProductionWorkerRegistry, CallableScientificExecutor,
)

def test_production_registry_rejects_reference_executor():
    registry = ProductionWorkerRegistry()
    try:
        registry.register(ExecutionKind.BENCHMARK, DeterministicExecutor())
    except ValueError:
        return
    raise AssertionError("reference executor must not enter production registry")

def test_production_callable_executor_has_verification_boundary():
    registry = ProductionWorkerRegistry()
    registry.register(
        ExecutionKind.SIMULATION,
        CallableScientificExecutor(
            ExecutionKind.SIMULATION,
            lambda request: {"status": "verified", "result": {"value": 42},
                              "evidence": {"environment_hash": "env:test", "seed_scores": [42.0]}},
        ),
    )
    assert registry.kinds() == ("simulation",)

def test_reference_execution_stays_non_scientific():
    fabric = ScientificExecutionFabric({ExecutionKind.BENCHMARK: DeterministicExecutor()})
    from laap.scientific_runtime import ExecutionRequest
    artifact = fabric.execute(ExecutionRequest("task:1", ExecutionKind.BENCHMARK, {"seed": 1}))
    assert artifact.evidence["execution"] == "deterministic-boundary"
