from __future__ import annotations
import json,sqlite3
from pathlib import Path
from .models import ExperimentPlan,ResearchRun
from ..runtime import EventStore, UnifiedResearchRuntime
from ..runtime.models import RuntimeStage

class ResearchStore:
    """Durable SQLite repository for the V2.10 control plane."""
    def __init__(self,path="data/mug_research.db"):
        self.path=path
        if path!=":memory:": Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path,check_same_thread=False,timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.row_factory=sqlite3.Row
        self.initialize()
        self.events = EventStore(self.db)
        self.runtime = UnifiedResearchRuntime(self.events)
    def initialize(self):
        schema=Path(__file__).with_name("schema_v210.sql").read_text()
        self.db.executescript(schema); self.db.commit()
    def save_plan(self,p:ExperimentPlan):
        self.db.execute("INSERT OR REPLACE INTO mug_research_plans VALUES (?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",(p.experiment_id,p.problem_id,p.hypothesis_id,p.benchmark_id,p.metric,json.dumps(p.seeds),p.budget_seconds,p.budget_tokens,p.objective,json.dumps(p.constraints)))
        self.db.commit()
        self.emit("research.plan.created", RuntimeStage.EXPERIMENT, p.experiment_id, {"problem_id":p.problem_id,"hypothesis_id":p.hypothesis_id,"benchmark_id":p.benchmark_id})
        return p
    def save_run(self,r:ResearchRun):
        self.db.execute("INSERT OR REPLACE INTO mug_research_runs VALUES (?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",(r.run_id,r.problem_id,r.plan_id,r.status,r.evidence_id,json.dumps(r.capability_delta),r.next_hypothesis,json.dumps(r.metadata)))
        self.db.commit()
        self.emit("research.run.persisted", RuntimeStage.EVIDENCE, r.run_id, {"problem_id":r.problem_id,"status":r.status,"evidence_id":r.evidence_id,"capability_delta":r.capability_delta})
        return r
    def list_runs(self,limit=50):
        return [dict(x) for x in self.db.execute("SELECT * FROM mug_research_runs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
    def runtime_health(self):
        return self.runtime.health()

    def emit(self, event_type, stage, subject_id, payload, trace_id=None, parent_event_id=None):
        return self.runtime.emit(event_type, stage, subject_id, payload, trace_id, parent_event_id)

    def trace(self, trace_id, limit=100):
        return self.events.trace(trace_id, limit)

    def stats(self):
        row=self.db.execute("SELECT COUNT(*) total, SUM(status='accepted') accepted, SUM(status='rejected') rejected FROM mug_research_runs").fetchone()
        return dict(row)
