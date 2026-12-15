import pytest

from laap_math.rsi import (
    ExperimentResult, ImprovementProposal, ResearchCycle, ResearchHypothesis,
    ResearchLoop, ResearchLoopConfig, VerificationGate,
)


class Generator:
    async def generate(self, problem_id):
        return ResearchHypothesis(
            "h1", problem_id, "find a better proof search heuristic",
            provenance=("mug:problem:p1",), confidence=0.9
        )


class Executor:
    async def run(self, spec):
        return ExperimentResult(
            spec.experiment_id, True, {"proof_rate": 0.25},
            artifacts=("artifact:run1",), evidence_refs=("ev:run1",)
        )


class Verifier:
    async def verify(self, result):
        return True, ("lean:certificate:1",)


class Improver:
    async def propose(self, hypothesis, result):
        return ImprovementProposal(
            "p1", "pending", "proof_router",
            "increase verified-proof candidates",
            {"proof_rate": 0.10}, 0.10,
            evidence_refs=result.evidence_refs
        )


@pytest.mark.asyncio
async def test_research_loop_is_hash_chained_and_gated():
    loop = ResearchLoop(
        Generator(), Executor(), Verifier(), Improver(),
        ResearchLoopConfig(max_cycles=2),
    )
    cycle = await loop.run("problem:p1")
    assert cycle.gate is VerificationGate.VERIFIED
    assert cycle.parent_trace_hash == "GENESIS"
    assert cycle.trace_hash == ResearchCycle.compute_trace_hash(
        cycle.cycle_id, "GENESIS", "h1", "exp:h1", "result:exp:h1", "p1"
    )


@pytest.mark.asyncio
async def test_improvement_requires_evidence_and_risk_budget():
    class Risky(Improver):
        async def propose(self, hypothesis, result):
            return ImprovementProposal(
                "p-risk", "pending", "model",
                "change", {"score": 1.0}, 0.99, evidence_refs=result.evidence_refs
            )

    loop = ResearchLoop(
        Generator(), Executor(), Verifier(), Risky(),
        ResearchLoopConfig(max_risk=0.2),
    )
    cycle = await loop.run("problem:p1")
    assert cycle.metadata["proposal_gate"] == "rejected"


@pytest.mark.asyncio
async def test_cycle_budget_is_bounded():
    loop = ResearchLoop(
        Generator(), Executor(), Verifier(), Improver(),
        ResearchLoopConfig(max_cycles=1),
    )
    await loop.run("problem:p1")
    with pytest.raises(RuntimeError):
        await loop.run("problem:p1")
