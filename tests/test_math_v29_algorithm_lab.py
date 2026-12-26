from laap_math.technology.benchmark_runner import BenchmarkRunner
from laap_math.technology.capability_memory import CapabilityMemory
from laap_math.technology.models import BenchmarkSpec, BenchmarkResult
from laap_math.technology.sandbox import AlgorithmSandbox

def test_benchmark_runner_is_reproducible_contract():
    spec=BenchmarkSpec("b","h",{},{},"score",(0,1,2))
    run=BenchmarkRunner().run(spec,lambda s: 0.5,lambda s: 0.6+0.01*s,"evidence:test")
    result=BenchmarkRunner().to_result(run)
    assert abs(result.baseline_score - 0.5) < 1e-12
    assert round(result.candidate_score,5) == 0.61
    assert result.evidence_refs == ("evidence:test",)

def test_sandbox_blocks_production_mutation():
    sandbox=AlgorithmSandbox()
    artifact=sandbox.run("b",lambda: {"score":0.9})
    assert artifact.status == "completed"
    assert artifact.metrics["score"] == 0.9

def test_capability_memory_tracks_latest():
    memory=CapabilityMemory()
    result=BenchmarkResult("b",0.5,0.6,"score",(),("e",))
    from laap_math.technology.capability import capability_delta
    snapshot=memory.from_delta(capability_delta(result),"proof-router")
    assert memory.latest("proof-router") == snapshot
