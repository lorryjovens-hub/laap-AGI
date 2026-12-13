from __future__ import annotations
import json
from .models import ExperimentPlan, ResearchRun
from ..runtime import EventStore, UnifiedResearchRuntime
from ..runtime.models import RuntimeStage
from ..runtime.repository import SQLiteResearchRepository
from ..runtime.jobs import ResearchJobQueue
from ..runtime.artifacts import ContentAddressedArtifactStore
from ..runtime.observability import MetricsRegistry


class ResearchStore:
    """Durable research repository and V2.12 production control-plane facade."""

    def __init__(self, path="data/mug_research.db"):
        self.repository = SQLiteResearchRepository(path)
        self.repository.initialize()
        self.db = self.repository.db
        self.events = EventStore(self.db)
        self.runtime = UnifiedResearchRuntime(self.events)
        self.jobs = ResearchJobQueue(self.db)
        self.artifacts = ContentAddressedArtifactStore(self.db)
        self.metrics = MetricsRegistry()

    def save_plan(self, p: ExperimentPlan):
        self.db.execute(
            "INSERT OR REPLACE INTO mug_research_plans VALUES (?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
            (p.experiment_id, p.problem_id, p.hypothesis_id, p.benchmark_id, p.metric,
             json.dumps(p.seeds), p.budget_seconds, p.budget_tokens, p.objective,
             json.dumps(p.constraints)),
        )
        self.db.commit()
        self.metrics.jobs_enqueued += 0
        self.emit("research.plan.created", RuntimeStage.EXPERIMENT, p.experiment_id,
                  {"problem_id": p.problem_id, "hypothesis_id": p.hypothesis_id, "benchmark_id": p.benchmark_id})
        return p

    def save_run(self, r: ResearchRun):
        self.db.execute(
            "INSERT OR REPLACE INTO mug_research_runs VALUES (?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
            (r.run_id, r.problem_id, r.plan_id, r.status, r.evidence_id,
             json.dumps(r.capability_delta), r.next_hypothesis, json.dumps(r.metadata)),
        )
        self.db.commit()
        self.emit("research.run.persisted", RuntimeStage.EVIDENCE, r.run_id,
                  {"problem_id": r.problem_id, "status": r.status, "evidence_id": r.evidence_id,
                   "capability_delta": r.capability_delta})
        return r

    def list_runs(self, limit=50):
        return [dict(x) for x in self.db.execute(
            "SELECT * FROM mug_research_runs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]

    def runtime_health(self):
        return self.runtime.health()

    def emit(self, event_type, stage, subject_id, payload, trace_id=None, parent_event_id=None):
        return self.runtime.emit(event_type, stage, subject_id, payload, trace_id, parent_event_id)

    def trace(self, trace_id, limit=100):
        return self.events.trace(trace_id, limit)

    def stats(self):
        row = self.db.execute(
            "SELECT COUNT(*) total, SUM(status='accepted') accepted, SUM(status='rejected') rejected FROM mug_research_runs"
        ).fetchone()
        return dict(row)

    def metrics_snapshot(self):
        return self.metrics.snapshot()
