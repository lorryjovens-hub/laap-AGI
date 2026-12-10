from laap_math.model_harness import *
import pytest

def spec(model_id, tasks, formal=()):
    return MathModelSpec(model_id,"test",MathModelCapability(frozenset(tasks),frozenset(formal)))

def test_registry_and_router():
    r=MathModelRegistry()
    r.register(spec("prover", [MathTaskType.PROOF_SEARCH], ["lean4"]))
    r.register(spec("reasoner", [MathTaskType.CONJECTURE_GENERATION]))
    assert MathModelRouter(r).select(ModelRequest(MathTaskType.PROOF_SEARCH,"x","", "lean4")).model_id=="prover"

def test_preferred_model():
    r=MathModelRegistry()
    r.register(spec("a",[MathTaskType.PROOF_SEARCH]))
    r.register(spec("b",[MathTaskType.PROOF_SEARCH]))
    assert MathModelRouter(r).select(ModelRequest(MathTaskType.PROOF_SEARCH,"x"),"b").model_id=="b"

def test_no_compatible_model():
    r=MathModelRegistry()
    with pytest.raises(LookupError): MathModelRouter(r).select(ModelRequest(MathTaskType.PROOF_REPAIR,"x"))

def test_ensemble_is_contextual():
    e=MathModelEnsemble().combine([ModelResponse("a","proof"),ModelResponse("b","proof"),ModelResponse("c","other")])
    assert e.consensus=="proof" and e.confidence == pytest.approx(2/3)
