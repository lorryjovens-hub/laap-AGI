"""Research-facing experiment service with evidence and event integration."""
from __future__ import annotations
from hashlib import sha256
import json
from .models import ExperimentSpec, ExperimentResult, ExperimentStatus
from .engine import ExperimentEngine
from ..evidence_kernel import Evidence, EvidenceKind, EvidenceTrust
from ..events import EventService, EventType
from ..failure_graph import FailureGraph, FailureKind, FailureRecord

class ExperimentService:
    def __init__(self, engine: ExperimentEngine, *, events: EventService | None = None, failures: FailureGraph | None = None):
        self.engine=engine
        self.events=events
        self.failures=failures or FailureGraph()

    def execute(self, spec: ExperimentSpec, *, run_id: str | None = None) -> ExperimentResult:
        if self.events:
            self.events.emit(EventType.EXPERIMENT_STARTED, spec.spec_id, {"spec_id":spec.spec_id}, 1)
        result=self.engine.execute(spec, run_id=run_id)
        if result.status is ExperimentStatus.FAILED:
            failure=FailureRecord.create(FailureKind.TOOL_FAILURE, spec.objective_id, result.summary,
                                          hypothesis_id=spec.hypothesis_id, run_id=result.run_id)
            self.failures.add(failure)
            result=ExperimentResult(**{**result.__dict__, "failure_id":failure.failure_id})
            if self.events:
                self.events.emit(EventType.EXPERIMENT_FAILED, result.run_id,
                                 {"failure_id":failure.failure_id,"error":result.summary}, 2)
                self.events.emit(EventType.FAILURE_RECORDED, failure.failure_id,
                                 {"kind":failure.kind.value,"objective_id":failure.objective_id,"fingerprint":failure.fingerprint}, 3)
            return result
        payload={"run_id":result.run_id,"result_hash":result.result_hash,
                 "counterexample_found":result.counterexample_found,"supports_hypothesis":result.supports_hypothesis}
        if self.events:
            self.events.emit(EventType.EXPERIMENT_COMPLETED, result.run_id, payload, 2)
        return result

    @staticmethod
    def to_evidence(result: ExperimentResult, spec: ExperimentSpec) -> Evidence:
        if result.status is not ExperimentStatus.SUCCEEDED:
            raise ValueError("only successful experiments can become evidence")
        kind=EvidenceKind.COUNTEREXAMPLE if result.counterexample_found else EvidenceKind.EXPERIMENT
        trust=EvidenceTrust.SUPPORT
        body={"run_id":result.run_id,"spec_id":spec.spec_id,"summary":result.summary,
              "observations":[o.__dict__ for o in result.observations]}
        return Evidence(
            evidence_id="laap:evidence:experiment:v1:sha256:"+sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            subject_id=spec.hypothesis_id or spec.objective_id,
            kind=kind, trust=trust, content_hash=result.result_hash,
            source_id=spec.tool_id, source_revision=spec.tool_version,
            environment_hash=spec.environment_hash, verified=False,
            metadata={"supports_hypothesis":result.supports_hypothesis},
        )
