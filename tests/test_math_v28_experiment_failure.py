import pytest
from laap_math.experiment import ExperimentKind, ExperimentSpec, DeterministicExperimentRunner, ExperimentEngine
from laap_math.experiment.service import ExperimentService
from laap_math.failure_graph import FailureGraph, FailureKind, FailureRecord
from laap_math.evidence_kernel import EvidenceKind, EvidenceTrust
from laap_math.events import EventService, EventType, InMemoryOutbox

def test_experiment_spec_identity_is_deterministic():
    a=ExperimentSpec.create("obj",ExperimentKind.SYMBOLIC,"check",parameters={"b":2,"a":1},seed=7)
    b=ExperimentSpec.create("obj","symbolic","check",parameters={"a":1,"b":2},seed=7)
    assert a.spec_id==b.spec_id

def test_experiment_produces_non_verifying_evidence():
    runner=DeterministicExperimentRunner()
    runner.register("check",lambda spec: {"ok":{"supports":True}})
    service=ExperimentService(ExperimentEngine(runner))
    spec=ExperimentSpec.create("obj",ExperimentKind.SYMBOLIC,"check",hypothesis_id="h")
    result=service.execute(spec,run_id="run-1")
    evidence=service.to_evidence(result,spec)
    assert evidence.kind is EvidenceKind.EXPERIMENT
    assert evidence.trust is EvidenceTrust.SUPPORT
    assert evidence.verified is False

def test_counterexample_is_negative_evidence():
    runner=DeterministicExperimentRunner()
    runner.register("search",lambda spec: {"witness":{"counterexample":True,"value":17}})
    service=ExperimentService(ExperimentEngine(runner))
    spec=ExperimentSpec.create("obj",ExperimentKind.COUNTEREXAMPLE,"search",hypothesis_id="h")
    result=service.execute(spec,run_id="run-2")
    assert result.counterexample_found
    evidence=service.to_evidence(result,spec)
    assert evidence.kind is EvidenceKind.COUNTEREXAMPLE

def test_failure_graph_deduplicates_fingerprints_and_links():
    graph=FailureGraph()
    a=FailureRecord.create(FailureKind.PROOF_FAILURE,"obj","same",hypothesis_id="h")
    b=FailureRecord.create(FailureKind.PROOF_FAILURE,"obj","same",hypothesis_id="h")
    graph.add(a); graph.add(b)
    assert len(graph.records)==1
    assert graph.dead_end_signatures("obj")==frozenset({a.fingerprint})

def test_failed_experiment_records_failure_and_event():
    outbox=InMemoryOutbox()
    events=EventService(outbox=outbox)
    runner=DeterministicExperimentRunner()
    service=ExperimentService(ExperimentEngine(runner),events=events)
    spec=ExperimentSpec.create("obj",ExperimentKind.SYMBOLIC,"missing")
    result=service.execute(spec,run_id="run-3")
    assert result.failure_id
    assert any(r.event.event_type is EventType.EXPERIMENT_FAILED for r in outbox.records.values())

def test_invalid_timeout_rejected():
    with pytest.raises(ValueError):
        ExperimentSpec.create("obj",ExperimentKind.NUMERICAL,"x",timeout_seconds=0)
