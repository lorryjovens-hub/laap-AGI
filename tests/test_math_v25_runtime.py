import pytest
from laap_math.model_harness import *
from laap_math.model_harness.budgets import ModelBudget
from laap_math.model_harness.runtime import MathModelRuntime
from laap_math.model_harness.proof_loop import LeanProofLoop
from laap_math.model_harness.verifier import VerificationResult,VerificationStatus

class Adapter:
    def __init__(self): self.n=0
    async def generate(self,request):
        self.n+=1
        return ModelResponse("prover","proof-"+str(self.n),1.0,0,1)

class Verifier:
    def __init__(self): self.n=0
    async def verify(self,source,formal_system):
        self.n+=1
        if self.n==2: return VerificationResult(VerificationStatus.VERIFIED,("ok",),"ev-2")
        return VerificationResult(VerificationStatus.FAILED,("syntax error",))

def spec():
    return MathModelSpec("prover","test",MathModelCapability(frozenset({MathTaskType.PROOF_SEARCH,MathTaskType.PROOF_REPAIR}),frozenset({"lean4"})))

@pytest.mark.asyncio
async def test_runtime_routes_and_accounts():
    registry=MathModelRegistry(); registry.register(spec())
    runtime=MathModelRuntime(MathModelRouter(registry),{"prover":Adapter()},ModelBudget(max_requests=2,max_total_output_tokens=2))
    out=await runtime.generate(ModelRequest(MathTaskType.PROOF_SEARCH,"prove","", "lean4",1))
    assert out.model.model_id=="prover" and runtime.state.requests==1

@pytest.mark.asyncio
async def test_proof_loop_repairs_until_verified():
    registry=MathModelRegistry(); registry.register(spec())
    runtime=MathModelRuntime(MathModelRouter(registry),{"prover":Adapter()})
    out=await LeanProofLoop(runtime,Verifier(),max_attempts=3).run("prove")
    assert out.status is VerificationStatus.VERIFIED and len(out.attempts)==2

def test_budget_rejects():
    registry=MathModelRegistry(); registry.register(spec())
    runtime=MathModelRuntime(MathModelRouter(registry),{"prover":Adapter()},ModelBudget(max_requests=1))
    assert runtime.state.admit(runtime.budget,4096)
    runtime.state.record(1,1)
    assert not runtime.state.admit(runtime.budget,1)
