from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .models import (
    ExperimentResult, ExperimentSpec, ImprovementProposal, ResearchCycle,
    ResearchHypothesis, VerificationGate,
)


class HypothesisGenerator(Protocol):
    async def generate(self, problem_id: str) -> ResearchHypothesis: ...


class ExperimentExecutor(Protocol):
    async def run(self, spec: ExperimentSpec) -> ExperimentResult: ...


class EvidenceVerifier(Protocol):
    async def verify(self, result: ExperimentResult) -> tuple[bool, tuple[str, ...]]: ...


class ImprovementGenerator(Protocol):
    async def propose(
        self, hypothesis: ResearchHypothesis, result: ExperimentResult
    ) -> ImprovementProposal | None: ...


@dataclass(frozen=True)
class ResearchLoopConfig:
    max_cycles: int = 1
    max_budget_tokens: int = 32_000
    max_risk: float = 0.35
    require_evidence: bool = True


class ResearchLoop:
    """Bounded RSI-ready loop.

    It improves research trajectories and emits successor proposals, but has
    no authority over weights, credentials, deployment, or production code.
    """

    def __init__(
        self,
        generator: HypothesisGenerator,
        executor: ExperimentExecutor,
        verifier: EvidenceVerifier,
        improver: ImprovementGenerator,
        config: ResearchLoopConfig | None = None,
    ):
        self.generator = generator
        self.executor = executor
        self.verifier = verifier
        self.improver = improver
        self.config = config or ResearchLoopConfig()
        self.trace_hash = "GENESIS"
        self.cycles: list[ResearchCycle] = []

    async def run(self, problem_id: str) -> ResearchCycle:
        if len(self.cycles) >= self.config.max_cycles:
            raise RuntimeError("research cycle budget exhausted")

        hypothesis = await self.generator.generate(problem_id)
        if not 0.0 <= hypothesis.confidence <= 1.0:
            raise ValueError("hypothesis confidence must be in [0,1]")

        experiment = ExperimentSpec(
            experiment_id=f"exp:{hypothesis.hypothesis_id}",
            hypothesis_id=hypothesis.hypothesis_id,
            objective=hypothesis.statement,
            budget_tokens=self.config.max_budget_tokens,
        )
        result = await self.executor.run(experiment)
        if result.experiment_id != experiment.experiment_id:
            raise ValueError("executor returned mismatched experiment")

        verified, evidence = await self.verifier.verify(result)
        if self.config.require_evidence and not evidence:
            verified = False

        result = ExperimentResult(
            experiment_id=result.experiment_id,
            success=result.success and verified,
            metrics=result.metrics,
            artifacts=result.artifacts,
            evidence_refs=result.evidence_refs + evidence,
            error=result.error,
        )

        proposal = None
        gate = VerificationGate.VERIFIED if result.success else VerificationGate.REJECTED
        if result.success:
            proposal = await self.improver.propose(hypothesis, result)
            if proposal is not None:
                if proposal.risk > self.config.max_risk or not proposal.evidence_refs:
                    proposal = ImprovementProposal(
                        **{**proposal.__dict__, "gate": VerificationGate.REJECTED}
                    )
                else:
                    proposal = ImprovementProposal(
                        **{**proposal.__dict__, "gate": VerificationGate.VERIFIED}
                    )

        cycle_id = f"cycle:{len(self.cycles) + 1}:{hypothesis.hypothesis_id}"
        result_id = f"result:{experiment.experiment_id}"
        proposal_id = proposal.proposal_id if proposal else None
        trace_hash = ResearchCycle.compute_trace_hash(
            cycle_id, self.trace_hash, hypothesis.hypothesis_id,
            experiment.experiment_id, result_id, proposal_id,
        )
        cycle = ResearchCycle(
            cycle_id=cycle_id,
            problem_id=problem_id,
            hypothesis_id=hypothesis.hypothesis_id,
            experiment_id=experiment.experiment_id,
            result_id=result_id,
            proposal_id=proposal_id,
            parent_trace_hash=self.trace_hash,
            trace_hash=trace_hash,
            gate=gate,
            metadata={
                "evidence_count": len(result.evidence_refs),
                "proposal_gate": proposal.gate.value if proposal else None,
            },
        )
        self.trace_hash = trace_hash
        self.cycles.append(cycle)
        return cycle
