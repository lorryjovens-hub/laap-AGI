from __future__ import annotations

import json
import uuid
from .models import ExperimentPlan, ResearchRun
from ..runtime import EventStore, UnifiedResearchRuntime
from ..runtime.models import RuntimeStage
from ..runtime.repository import SQLiteResearchRepository
from ..runtime.jobs import ResearchJobQueue
from ..runtime.artifacts import ContentAddressedArtifactStore
from ..runtime.observability import MetricsRegistry
from ..runtime.action_orchestrator import ResearchActionOrchestrator
from ..runtime.evidence_kernel import EvidenceKernel
from ..runtime.capability_ledger import CapabilityLedger
from ..scholar import ScholarResearchSystem, ScholarProfile, Manuscript, ManuscriptStatus
from ..science_brain import ResearchMemory, MemoryItem, CapabilityCausalGraph, HypothesisEngine, ResearchSwarmCoordinator, MathematicalUniverse, EvidenceKernel2
from ..digital_life import DigitalResearchLife, SensorySignal, SignalType
from ..digital_life.cognition import Goal
from ..digital_life.persistence import LifePersistence
from ..multimodal import OutputModality, OutputRequest, MultimodalOutputRouter, OutputPolicy, TextRenderer, SpeechRenderer, ImageRenderer, VideoRenderer, UIStateRenderer, StructuredRenderer
from ..exploration import ExplorationEngine, MultidisciplinaryPlanner, Domain, ResearchMethod, ResearchQuestion, ExplorationPlan, ExplorationResult
from laap.scientific_runtime import (ScientificExecutionFabric, DeterministicExecutor, ExecutionKind, ResearchWorkerFabric, ProductionWorkerRegistry, EndToEndDiscoveryCycle, AutonomousScientificScheduler)
from laap.scientific_runtime.learning_core import ScientificLearningCore, RecursiveDiscoveryPolicy


class ResearchStore:
    """Durable research repository and V2.14 production control-plane facade."""

    def __init__(self, path="data/mug_research.db"):
        self.repository = SQLiteResearchRepository(path)
        self.repository.initialize()
        self.db = self.repository.db
        self.events = EventStore(self.db)
        self.runtime = UnifiedResearchRuntime(self.events)
        self.jobs = ResearchJobQueue(self.db)
        self.artifacts = ContentAddressedArtifactStore(self.db)
        self.metrics = MetricsRegistry()
        self.evidence_kernel = EvidenceKernel(self.artifacts, self.events)
        self.capability_ledger = CapabilityLedger(self.db)
        self.scholar = ScholarResearchSystem()
        self.science_memory = ResearchMemory()
        self.causal_graph = CapabilityCausalGraph()
        self.hypothesis_engine = HypothesisEngine()
        self.swarm = ResearchSwarmCoordinator()
        self.universe = MathematicalUniverse()
        self.evidence_kernel_2 = EvidenceKernel2()
        self.digital_lives = {}
        self.life_persistence = LifePersistence(self.db)
        self.multimodal = MultimodalOutputRouter([TextRenderer(), SpeechRenderer(), ImageRenderer(), VideoRenderer(), UIStateRenderer(), StructuredRenderer()], OutputPolicy())
        self.execution_fabric = ScientificExecutionFabric({
            ExecutionKind.PROOF: DeterministicExecutor(),
            ExecutionKind.SIMULATION: DeterministicExecutor(),
            ExecutionKind.BENCHMARK: DeterministicExecutor(),
            ExecutionKind.EXPERIMENT: DeterministicExecutor(),
        })
        self.production_workers = ProductionWorkerRegistry()
        self.discovery_cycle = EndToEndDiscoveryCycle(self)
        self.autonomous_scheduler = AutonomousScientificScheduler(self)
        self.learning_core = ScientificLearningCore(
            self.db, self.capability_ledger, self.hypothesis_engine, RecursiveDiscoveryPolicy()
        )
        self.worker_fabric = ResearchWorkerFabric(self.jobs, self.execution_fabric, self.artifacts)
        self.action_orchestrator = ResearchActionOrchestrator(
            self.jobs, self.emit, record_gate=self.record_evidence_decision
        )

    def create_multimodal_output(self, life_id, content, modalities, locale="zh-CN", voice=None, style=None, target="user", metadata=None, request_id=None):
        request_id = request_id or f"output:{uuid.uuid4().hex}"
        parsed = tuple(m if isinstance(m, OutputModality) else OutputModality(m) for m in modalities)
        request = OutputRequest(request_id, life_id, parsed, content, locale, voice, style, target, metadata or {})
        envelope = self.multimodal.render(request)
        raw = json.dumps({"request_id": request_id, "life_id": life_id, "modalities": [m.value for m in parsed], "target": target, "content": content, "locale": locale, "voice": voice, "style": style, "metadata": metadata or {}}, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode()
        import hashlib
        request_digest = hashlib.sha256(raw).hexdigest()
        self.db.execute("INSERT OR REPLACE INTO mug_output_requests (request_id,life_id,modalities_json,target,status,request_digest) VALUES (?,?,?,?,?,?)", (request_id, life_id, json.dumps([m.value for m in parsed]), target, "prepared", request_digest))
        for artifact in envelope.artifacts:
            self.db.execute("INSERT OR REPLACE INTO mug_output_artifacts (artifact_id,request_id,modality,mime_type,status,content_json,digest,metadata_json) VALUES (?,?,?,?,?,?,?,?)", (artifact.artifact_id, request_id, artifact.modality.value, artifact.mime_type, artifact.status, json.dumps(artifact.content, ensure_ascii=False, default=str), artifact.digest, json.dumps(artifact.metadata, ensure_ascii=False, default=str)))
        self.db.commit()
        self.emit("life.output.prepared", RuntimeStage.EVIDENCE, life_id, {"request_id": request_id, "modalities": [m.value for m in parsed], "artifact_ids": [a.artifact_id for a in envelope.artifacts], "digest": envelope.digest})
        return {"request_id": request_id, "life_id": life_id, "status": "prepared", "digest": envelope.digest, "policy": envelope.policy, "artifacts": [a.__dict__ for a in envelope.artifacts]}

    def multimodal_output_history(self, life_id=None, limit=50):
        if life_id:
            rows = self.db.execute("SELECT * FROM mug_output_requests WHERE life_id=? ORDER BY created_at DESC LIMIT ?", (life_id, limit)).fetchall()
        else:
            rows = self.db.execute("SELECT * FROM mug_output_requests ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def create_exploration_question(self, title, statement, domains, methods, priority=0.5, parent_id=None, metadata=None):
        engine = ExplorationEngine(MultidisciplinaryPlanner())
        domain_values = [d if isinstance(d, Domain) else Domain(d) for d in domains]
        method_values = [m if isinstance(m, ResearchMethod) else ResearchMethod(m) for m in methods]
        question = engine.create_question(title, statement, domain_values, method_values)
        question.priority = priority
        question.parent_id = parent_id
        question.metadata = metadata or {}
        self.db.execute("INSERT OR REPLACE INTO mug_exploration_questions VALUES (?,?,?,?,?,?,?,?,?,?)",
            (question.question_id, question.title, question.statement, json.dumps([d.value for d in question.domains]),
             json.dumps([m.value for m in question.methods]), question.priority, question.status.value,
             question.parent_id, json.dumps(question.metadata), __import__("time").time()))
        self.db.commit()
        return question

    def plan_exploration(self, question_id):
        row = self.db.execute("SELECT * FROM mug_exploration_questions WHERE question_id=?", (question_id,)).fetchone()
        if not row: raise KeyError(question_id)
        q = ResearchQuestion(row["question_id"], row["title"], row["statement"],
                             tuple(Domain(x) for x in json.loads(row["domains_json"])),
                             tuple(ResearchMethod(x) for x in json.loads(row["methods_json"])),
                             row["priority"], __import__("enum").Enum("Status", {"PROPOSED":"proposed"}).PROPOSED if False else __import__("laap_math.exploration.models", fromlist=["ExplorationStatus"]).ExplorationStatus(row["status"]),
                             row["parent_id"], json.loads(row["metadata_json"]))
        plan = ExplorationEngine(MultidisciplinaryPlanner()).plan(q)
        self.db.execute("INSERT OR REPLACE INTO mug_exploration_plans VALUES (?,?,?,?,?,?,?,?)",
            (plan.plan_id, plan.question_id, json.dumps(plan.stages), json.dumps(plan.domain_roles),
             json.dumps(plan.required_evidence), json.dumps(plan.risks), plan.estimated_compute, plan.created_at))
        self.db.commit()
        return plan

    def exploration_questions(self, limit=50):
        rows=self.db.execute("SELECT * FROM mug_exploration_questions ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [dict(r) for r in rows]

    def exploration_plans(self, question_id=None, limit=50):
        if question_id:
            rows=self.db.execute("SELECT * FROM mug_exploration_plans WHERE question_id=? ORDER BY created_at DESC LIMIT ?",(question_id,limit)).fetchall()
        else:
            rows=self.db.execute("SELECT * FROM mug_exploration_plans ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [dict(r) for r in rows]

    def save_plan(self, p: ExperimentPlan):
        self.db.execute(
            "INSERT OR REPLACE INTO mug_research_plans VALUES (?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
            (p.experiment_id, p.problem_id, p.hypothesis_id, p.benchmark_id, p.metric,
             json.dumps(p.seeds), p.budget_seconds, p.budget_tokens, p.objective,
             json.dumps(p.constraints)),
        )
        self.db.commit()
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

    def record_capability_snapshot(self, snapshot_id, node_id, benchmark_id, metric, baseline_score, candidate_score, absolute_delta, relative_delta, confidence, evidence_refs=(), trace_id=None):
        self.db.execute(
            """INSERT OR REPLACE INTO mug_capability_snapshots
            (snapshot_id,node_id,benchmark_id,metric,baseline_score,candidate_score,absolute_delta,
             relative_delta,confidence,evidence_refs_json,trace_id)
             VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (snapshot_id,node_id,benchmark_id,metric,baseline_score,candidate_score,absolute_delta,
             relative_delta,confidence,json.dumps(list(evidence_refs)),trace_id),
        )
        self.db.commit()
        self.emit("capability.snapshot.recorded", RuntimeStage.EVIDENCE, snapshot_id,
                  {"node_id":node_id,"benchmark_id":benchmark_id,"relative_delta":relative_delta,"confidence":confidence},
                  trace_id)
        return snapshot_id

    def capability_history(self, node_id=None, limit=50):
        if node_id:
            rows=self.db.execute("SELECT * FROM mug_capability_snapshots WHERE node_id=? ORDER BY created_at DESC LIMIT ?",(node_id,limit)).fetchall()
        else:
            rows=self.db.execute("SELECT * FROM mug_capability_snapshots ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [dict(x) for x in rows]

    def record_provenance(self, provenance_id, node_id, stage, subject_id, event_id=None, trace_id=None, artifact_id=None, evidence_digest=None, metadata=None):
        self.db.execute(
            """INSERT OR REPLACE INTO mug_research_provenance
            (provenance_id,node_id,stage,subject_id,event_id,trace_id,artifact_id,evidence_digest,metadata_json)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (provenance_id,node_id,stage,subject_id,event_id,trace_id,artifact_id,evidence_digest,json.dumps(metadata or {})),
        )
        self.db.commit()
        return provenance_id

    def provenance_history(self, node_id=None, limit=100):
        if node_id:
            rows=self.db.execute("SELECT * FROM mug_research_provenance WHERE node_id=? ORDER BY created_at DESC LIMIT ?",(node_id,limit)).fetchall()
        else:
            rows=self.db.execute("SELECT * FROM mug_research_provenance ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [dict(x) for x in rows]

    def record_evidence_decision(self, evidence_id, job_id, decision, evidence_digest, reasons=(), trace_id=None):
        decision_id = f"decision:{uuid.uuid4().hex}"
        self.db.execute(
            """INSERT INTO mug_evidence_decisions
            (decision_id,evidence_id,job_id,decision,evidence_digest,reasons_json,trace_id)
            VALUES (?,?,?,?,?,?,?)""",
            (decision_id,evidence_id,job_id,decision,evidence_digest,json.dumps(list(reasons)),trace_id),
        )
        self.db.commit()
        return decision_id

    def evidence_decisions(self, evidence_id=None, limit=100):
        if evidence_id:
            rows=self.db.execute(
                "SELECT * FROM mug_evidence_decisions WHERE evidence_id=? ORDER BY created_at DESC LIMIT ?",
                (evidence_id,limit),
            ).fetchall()
        else:
            rows=self.db.execute(
                "SELECT * FROM mug_evidence_decisions ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            item["reasons"]=json.loads(item.pop("reasons_json","[]"))
            result.append(item)
        return result

    def create_research_action(self, node_id, action, payload=None, idempotency_key=None):
        payload = dict(payload or {})
        payload.update({"node_id": node_id, "action": action})
        key = idempotency_key or f"action:{node_id}:{action}:{uuid.uuid4().hex}"
        job = self.jobs.enqueue(f"node:{node_id}:{action}", payload, key)
        trace_id = payload.get("trace_id") or f"trace:{uuid.uuid4().hex}"
        self.emit("research.action.requested", RuntimeStage.EXPERIMENT, node_id,
                  {"action":action,"job_id":job.job_id}, trace_id)
        return {"job_id":job.job_id,"trace_id":trace_id,"action":action,"node_id":node_id,"status":job.status.value}


    def register_production_worker(self, kind, executor):
        """Explicitly register a real scientific adapter without replacing the reference fabric."""
        kind = kind if isinstance(kind, ExecutionKind) else ExecutionKind(kind)
        self.production_workers.register(kind, executor)
        self.execution_fabric.register(kind, executor)
        return {"kind": kind.value, "registered": True, "workers": list(self.production_workers.kinds())}

    def start_discovery_cycle(self, cycle_id, question_id, statement, observations, gaps, domains=None):
        result = self.discovery_cycle.start(
            cycle_id, question_id, statement, observations, gaps, domains
        )
        return result.__dict__

    def save_discovery_cycle(self, cycle_id, question_id, status, hypothesis_ids, job_ids, observations, gaps):
        self.db.execute(
            """INSERT OR REPLACE INTO mug_scientific_discovery_cycles
            (cycle_id,question_id,status,hypothesis_ids_json,job_ids_json,observations_json,gaps_json,updated_at)
            VALUES (?,?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
            (cycle_id, question_id, status, json.dumps(list(hypothesis_ids)),
             json.dumps(list(job_ids)), json.dumps(list(observations)), json.dumps(list(gaps))),
        )
        self.db.commit()

    def discovery_cycles(self, question_id=None, limit=50):
        if question_id:
            rows = self.db.execute(
                "SELECT * FROM mug_scientific_discovery_cycles WHERE question_id=? ORDER BY created_at DESC LIMIT ?",
                (question_id, limit),
            ).fetchall()
        else:
            rows = self.db.execute(
                "SELECT * FROM mug_scientific_discovery_cycles ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def dispatch_scientific_jobs(self, max_jobs=1, worker_id="scientific-auto-worker"):
        results = self.autonomous_scheduler.dispatch(max_jobs, worker_id)
        return [item.__dict__ for item in results]

    def record_scientific_learning(self, evidence, decision_id, learning_kind="accepted_evidence"):
        if not evidence.get("evidence_id") or not decision_id:
            raise ValueError("accepted learning requires evidence_id and decision_id")
        learning_id = f"learning:{uuid.uuid4().hex}"
        content = {"job_id": evidence.get("job_id"), "cycle_id": evidence.get("cycle_id"),
                   "hypothesis_id": evidence.get("hypothesis_id"), "status": evidence.get("status"),
                   "kernel_digest": evidence.get("kernel_digest"), "metric": evidence.get("metric")}
        sql = "INSERT INTO mug_scientific_learning_events (learning_id,job_id,cycle_id,hypothesis_id,evidence_id,decision_id,learning_kind,content_json,evidence_digest,trace_id) VALUES (?,?,?,?,?,?,?,?,?,?)"
        self.db.execute(sql, (learning_id, evidence.get("job_id"), evidence.get("cycle_id"),
            evidence.get("hypothesis_id"), evidence["evidence_id"], decision_id, learning_kind,
            json.dumps(content, sort_keys=True, default=str),
            evidence.get("kernel_digest") or evidence.get("artifact_digest") or "",
            evidence.get("trace_id")))
        self.db.commit()
        memory_id = f"learning:{learning_id}"
        self.remember_research(MemoryItem(memory_id=memory_id, kind="evidence",
            content=json.dumps(content, sort_keys=True, default=str), confidence=1.0,
            evidence_ids=(evidence["evidence_id"],), tags=("accepted", learning_kind),
            metadata={"decision_id": decision_id, "trace_id": evidence.get("trace_id")}))
        return {"learning_id": learning_id, "memory_id": memory_id}

    def scientific_learning(self, cycle_id=None, hypothesis_id=None, limit=100):
        if cycle_id:
            rows = self.db.execute("SELECT * FROM mug_scientific_learning_events WHERE cycle_id=? ORDER BY created_at DESC LIMIT ?", (cycle_id, limit)).fetchall()
        elif hypothesis_id:
            rows = self.db.execute("SELECT * FROM mug_scientific_learning_events WHERE hypothesis_id=? ORDER BY created_at DESC LIMIT ?", (hypothesis_id, limit)).fetchall()
        else:
            rows = self.db.execute("SELECT * FROM mug_scientific_learning_events ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]


    def scientific_memory(self, query=None, kind=None, tag=None, limit=50):
        return self.learning_core.recall(query=query, kind=kind, tag=tag, limit=limit)

    def scientific_learning_status(self):
        return self.learning_core.status()

    def propose_next_hypotheses(self, problem_id, observations=(), gaps=(), cycle_depth=0):
        hypotheses = self.learning_core.propose_next_hypotheses(
            problem_id=problem_id, observations=observations, gaps=gaps,
            cycle_depth=cycle_depth,
        )
        return [h.__dict__ for h in hypotheses]

    def link_discovery_cycles(self, parent_cycle_id, child_cycle_id,
                              parent_hypothesis_id=None, child_hypothesis_id=None,
                              depth=1):
        if depth < 1:
            raise ValueError("discovery link depth must be >= 1")
        if depth > self.learning_core.policy.max_depth:
            raise ValueError("discovery depth exceeds recursive discovery policy")
        self.db.execute(
            "INSERT OR REPLACE INTO mug_scientific_discovery_links "
            "(parent_cycle_id,child_cycle_id,parent_hypothesis_id,child_hypothesis_id,depth) "
            "VALUES (?,?,?,?,?)",
            (parent_cycle_id, child_cycle_id, parent_hypothesis_id,
             child_hypothesis_id, depth),
        )
        self.db.commit()
        return {"parent_cycle_id": parent_cycle_id, "child_cycle_id": child_cycle_id, "depth": depth}

    def recursive_discovery_status(self, cycle_id):
        row = self.db.execute(
            "SELECT COALESCE(MAX(depth),0) AS depth, COUNT(*) AS children "
            "FROM mug_scientific_discovery_links WHERE parent_cycle_id=?",
            (cycle_id,),
        ).fetchone()
        return dict(row)


    def add_life_goal(self, life_id, title, level=1, parent_id=None, priority=0.5):
        life = self.digital_lives.get(life_id) or self.load_digital_life(life_id)
        if life is None:
            life = self.create_digital_life(life_id)
        if not 0.0 <= float(priority) <= 1.0:
            raise ValueError("goal priority must be between 0 and 1")
        goal_id = f"goal:{uuid.uuid4().hex}"
        goal = Goal(goal_id, str(title), int(level), parent_id, float(priority), "active")
        life.add_goal(goal)
        self.db.execute(
            "INSERT INTO mug_life_goals(goal_id,life_id,title,level,parent_id,priority,status) "
            "VALUES (?,?,?,?,?,?,?)",
            (goal.goal_id, life_id, goal.title, goal.level, goal.parent_id, goal.priority, goal.status),
        )
        life.set_goal(goal_id)
        self.persist_life_state(life)
        self.db.commit()
        return goal.__dict__

    def run_life_research_cycle(self, life_id, parent_cycle_id=None, max_depth=3):
        life = self.digital_lives.get(life_id) or self.load_digital_life(life_id)
        if life is None:
            raise KeyError(f"digital life not found: {life_id}")
        active_goal = life.goals.top()
        goal_id = active_goal.goal_id if active_goal else life.state.active_goal
        if not goal_id:
            raise ValueError("digital life needs an active research goal before starting discovery")
        goal = active_goal.title if active_goal else str(goal_id)
        depth = 0
        if parent_cycle_id:
            parent = self.db.execute(
                "SELECT depth FROM mug_life_discovery_cycles WHERE life_id=? AND cycle_id=?",
                (life_id, parent_cycle_id),
            ).fetchone()
            if parent is None:
                raise ValueError("parent discovery cycle does not exist for this life")
            depth = int(parent["depth"]) + 1
        if depth >= max_depth:
            raise ValueError("digital life discovery depth budget exhausted")
        cycle_id = f"life-cycle:{uuid.uuid4().hex}"
        question_id = f"life-question:{uuid.uuid4().hex}"
        signals = list(life.perception.buffer)[-12:]
        observations = [
            f"{signal.type.value}: {json.dumps(signal.content, ensure_ascii=False, sort_keys=True, default=str)}"
            for signal in signals
        ]
        if not observations:
            observations = [f"Current goal: {goal}", "No external observation has been ingested yet."]
        reflection = life.reflect()
        gaps = [
            f"investigate: {question}" for question in reflection.get("questions", [])
        ][:4]
        gaps.append(f"identify measurable progress toward goal: {goal}")
        result = self.discovery_cycle.start(
            cycle_id, question_id, f"Life goal: {goal}",
            observations, gaps, domains=[],
        )
        self.db.execute(
            "INSERT INTO mug_life_discovery_cycles"
            "(life_id,cycle_id,goal_id,question_id,parent_cycle_id,depth,status) "
            "VALUES (?,?,?,?,?,?,?)",
            (life_id, cycle_id, goal_id, question_id, parent_cycle_id, depth, result.status),
        )
        if parent_cycle_id:
            self.link_discovery_cycles(
                parent_cycle_id, cycle_id, depth=depth
            )
        life._event("scientific_discovery_started", {
            "cycle_id": cycle_id, "question_id": question_id,
            "goal_id": goal_id, "hypothesis_ids": list(result.hypothesis_ids),
            "job_ids": list(result.job_ids), "depth": depth,
        })
        event = life.events[-1]
        self.db.execute(
            "INSERT OR IGNORE INTO mug_life_events(event_id,life_id,phase,event_type,payload_json) "
            "VALUES (?,?,?,?,?)",
            (event.event_id, life_id, event.phase.value, event.event_type,
             json.dumps(event.payload, sort_keys=True, default=str)),
        )
        self._persist_life_event(life, event)
        reflection_id = f"reflection:{uuid.uuid4().hex}"
        self.db.execute(
            "INSERT INTO mug_life_reflection_records(reflection_id,life_id,cycle_id,reflection_json) "
            "VALUES (?,?,?,?)",
            (reflection_id, life_id, cycle_id, json.dumps(reflection, sort_keys=True, default=str)),
        )
        self.persist_life_state(life)
        self.db.commit()
        return {
            "life_id": life_id, "cycle_id": result.cycle_id,
            "question_id": result.question_id,
            "hypothesis_ids": list(result.hypothesis_ids),
            "job_ids": list(result.job_ids), "status": result.status,
            "parent_cycle_id": parent_cycle_id, "depth": depth,
            "reflection_id": reflection_id,
        }

    def life_discovery_history(self, life_id, limit=50):
        limit = max(1, min(int(limit), 200))
        rows = self.db.execute(
            "SELECT * FROM mug_life_discovery_cycles WHERE life_id=? "
            "ORDER BY created_at DESC LIMIT ?", (life_id, limit)
        ).fetchall()
        return [dict(row) for row in rows]

    def execute_scientific_job(self, job_id, worker_id="scientific-reference-worker"):
        """Execute through the unified worker fabric and require Evidence Kernel verification."""
        job = self.jobs.claim(worker_id, job_id=job_id)
        if job is None:
            return {"status": "unavailable", "job_id": job_id}
        if job.status.value != "running":
            return {"status": job.status.value, "job_id": job_id}
        trace_id = str(job.payload.get("trace_id") or f"trace:{uuid.uuid4().hex}")
        try:
            result = self.worker_fabric.execute_job(job, worker_id)
            self.emit(
                "scientific.execution.completed",
                RuntimeStage.EXPERIMENT,
                job_id,
                {"worker_id": worker_id, "execution_digest": result.execution.digest,
                 "status": result.execution.status},
                trace_id,
            )
            result.evidence["trace_id"] = trace_id
            kernel = self.evidence_kernel.verify(result.evidence)
            decision = "accept" if kernel.accepted else "reject"
            decision_id = self.record_evidence_decision(
                result.evidence["evidence_id"], job_id, decision, kernel.digest,
                kernel.reasons, trace_id,
            )
            enriched = {
                **result.evidence,
                "kernel_accepted": kernel.accepted,
                "kernel_digest": kernel.digest,
                "kernel_reasons": list(kernel.reasons),
                "decision_id": decision_id,
                "trace_id": trace_id,
            }
            if kernel.accepted:
                self.jobs.complete(job_id, enriched)
                self.record_scientific_learning(enriched, decision_id)
                self.learning_core.record_accepted_evidence(enriched, decision_id)
                self._update_discovery_cycle_after_job(enriched)
                status = "accepted"
            else:
                self.jobs.fail(job_id, "evidence kernel rejected: " + ("; ".join(kernel.reasons) or "evidence rejected"))
                self.learning_core.record_failure(evidence=enriched, reason="; ".join(kernel.reasons) or "evidence rejected")
                status = "rejected"
            self.emit("scientific.execution.finalized", RuntimeStage.EVIDENCE, job_id, enriched, trace_id)
            return {"job_id": job_id, "status": status, "evidence": enriched}
        except Exception as exc:
            failed = self.jobs.fail(job_id, str(exc))
            return {"job_id": job_id, "status": failed.status.value, "error": str(exc)}

    def _update_discovery_cycle_after_job(self, evidence):
        cycle_id = evidence.get("cycle_id")
        if not cycle_id:
            return
        row = self.db.execute("SELECT job_ids_json FROM mug_scientific_discovery_cycles WHERE cycle_id=?", (cycle_id,)).fetchone()
        if not row:
            return
        job_ids = json.loads(row["job_ids_json"])
        if not job_ids:
            return
        placeholders = ",".join("?" for _ in job_ids)
        rows = self.db.execute(f"SELECT status FROM mug_research_jobs WHERE job_id IN ({placeholders})", tuple(job_ids)).fetchall()
        statuses = {str(r["status"]) for r in rows}
        status = "completed" if statuses and statuses.issubset({"succeeded"}) else ("evidence_ready" if {"failed","dead_letter"} & statuses else "running")
        self.db.execute("UPDATE mug_scientific_discovery_cycles SET status=?,updated_at=CURRENT_TIMESTAMP WHERE cycle_id=?", (status, cycle_id))
        self.db.execute("UPDATE mug_life_discovery_cycles SET status=? WHERE cycle_id=?", (status, cycle_id))
        self.db.commit()

    def execute_next_research_action(self, worker_id="local-research-worker"):
        result = self.action_orchestrator.execute_next(worker_id)
        return result.__dict__ if result else None

    async def execute_domain_action(self, job_id, worker_id="local-research-worker"):
        result = await self.action_orchestrator.execute_domain_job(job_id, worker_id)
        return result.__dict__ if result else None

    async def execute_next_domain_action(self, worker_id="local-research-worker"):
        result = await self.action_orchestrator.execute_next_domain(worker_id)
        return result.__dict__ if result else None

    def metrics_snapshot(self):
        return self.metrics.snapshot()


    def verify_evidence_kernel(self, evidence):
        return self.evidence_kernel.verify(evidence)

    def append_capability_claim(self, **kwargs):
        """Capability claims must be backed by an accepted evidence decision."""
        return self.capability_ledger.append(**kwargs)

    def capability_ledger_history(self, node_id=None, limit=100):
        return self.capability_ledger.history(node_id, limit)


    def save_scholar(self, profile: ScholarProfile):
        self.db.execute("INSERT OR REPLACE INTO mug_scholars(scholar_id,name,affiliation,fields_json,roles_json,agent_id) VALUES (?,?,?,?,?,?)",
            (profile.scholar_id,profile.name,profile.affiliation,json.dumps(profile.fields),json.dumps([x.value for x in profile.roles]),profile.agent_id))
        self.db.commit(); self.scholar.register_scholar(profile); return profile

    def save_manuscript(self, manuscript: Manuscript):
        self.db.execute("INSERT OR REPLACE INTO mug_manuscripts(manuscript_id,title,abstract,sections_json,evidence_ids_json,formulas_json,status,authors_json,keywords_json) VALUES (?,?,?,?,?,?,?,?,?)",
            (manuscript.manuscript_id, manuscript.title, manuscript.abstract, json.dumps(manuscript.sections),
             json.dumps(manuscript.evidence_ids), json.dumps([f.__dict__ for f in manuscript.formulas]),
             manuscript.status.value, json.dumps(manuscript.authors), json.dumps(manuscript.keywords)))
        self.db.commit(); self.scholar.create_manuscript(manuscript); return manuscript

    def advance_manuscript(self, manuscript_id, target):
        manuscript=self.scholar.advance(manuscript_id, ManuscriptStatus(target))
        return self.save_manuscript(manuscript)

    def manuscript(self, manuscript_id):
        row=self.db.execute("SELECT * FROM mug_manuscripts WHERE manuscript_id=?",(manuscript_id,)).fetchone()
        return dict(row) if row else None


    def certify_evidence_v2(self, evidence):
        return self.evidence_kernel_2.certify(evidence)

    def remember_research(self, item: MemoryItem):
        self.db.execute("INSERT OR REPLACE INTO mug_research_memory(memory_id,kind,content,confidence,evidence_ids_json,tags_json,metadata_json) VALUES (?,?,?,?,?,?,?)",
            (item.memory_id,item.kind,item.content,item.confidence,json.dumps(item.evidence_ids),json.dumps(item.tags),json.dumps(item.metadata)))
        self.db.commit(); return self.science_memory.remember(item)

    def add_causal_edge(self, edge):
        import uuid
        self.db.execute("INSERT INTO mug_capability_causal_edges(edge_id,source_id,target_id,relation,confidence,evidence_ids_json) VALUES (?,?,?,?,?,?)",
            (f"edge:{uuid.uuid4().hex}",edge.source_id,edge.target_id,edge.relation,edge.confidence,json.dumps(edge.evidence_ids)))
        self.db.commit(); return edge

    def save_hypothesis(self, problem_id, hypothesis):
        self.db.execute("INSERT OR REPLACE INTO mug_hypotheses(hypothesis_id,problem_id,statement,rationale,priority,falsifier,source_memory_ids_json,required_evidence_json,status) VALUES (?,?,?,?,?,?,?,?,?)",
            (hypothesis.hypothesis_id,problem_id,hypothesis.statement,hypothesis.rationale,hypothesis.priority,hypothesis.falsifier,
             json.dumps(hypothesis.source_memory_ids),json.dumps(hypothesis.required_evidence),hypothesis.status))
        self.db.commit(); return hypothesis

    def plan_swarm(self, hypothesis):
        tasks=self.swarm.plan(hypothesis.__dict__)
        for task in tasks:
            self.db.execute("INSERT OR REPLACE INTO mug_swarm_tasks(task_id,hypothesis_id,role,objective,dependencies_json,status) VALUES (?,?,?,?,?,?)",
                (task.task_id,hypothesis["hypothesis_id"],task.role.value,task.objective,json.dumps(task.dependencies),task.status))
        self.db.commit(); return tasks


    def save_life_cognition(self, life):
        self.db.execute("INSERT OR REPLACE INTO mug_life_self_models(life_id,identity,model_json,updated_at) VALUES (?,?,?,CURRENT_TIMESTAMP)",(life.life_id,life.self_model.identity,json.dumps(life.self_model.snapshot())))
        for goal in life.goals.active():
            self.db.execute("INSERT OR REPLACE INTO mug_life_goals(goal_id,life_id,title,level,parent_id,priority,status) VALUES (?,?,?,?,?,?,?)",(goal.goal_id,life.life_id,goal.title,goal.level,goal.parent_id,goal.priority,goal.status))
        reflection=life.reflect()
        self.db.execute("INSERT OR REPLACE INTO mug_life_reflections(reflection_id,life_id,cycle,reflection_json) VALUES (?,?,?,?)",(f"reflection:{life.life_id}:{life.state.cycle}",life.life_id,life.state.cycle,json.dumps(reflection)))
        self.db.commit(); return reflection

    def create_digital_life(self, life_id):
        life=DigitalResearchLife(life_id); self.digital_lives[life_id]=life
        self.db.execute("INSERT OR REPLACE INTO mug_digital_lives(life_id,phase,state_json,goal,world_snapshot_json) VALUES (?,?,?,?,?)",
            (life_id,life.state.phase.value,json.dumps(life.state.__dict__,default=str),None,json.dumps(life.world.snapshot())))
        self.db.commit(); return life

    def get_digital_life(self, life_id):
        return self.digital_lives.get(life_id)


    def load_digital_life(self, life_id):
        """Reconstruct a fresh digital life from durable state."""
        row = self.db.execute(
            "SELECT life_id FROM mug_digital_lives WHERE life_id=?",
            (life_id,),
        ).fetchone()
        if row is None:
            return None
        life = DigitalResearchLife(life_id)
        self.life_persistence.hydrate(life)
        self.digital_lives[life_id] = life
        return life


    def persist_life_state(self, life):
        state = life.state
        self.db.execute(
            "UPDATE mug_digital_lives SET phase=?, state_json=?, goal=?, world_snapshot_json=?, "
            "state_version=state_version+1, updated_at=CURRENT_TIMESTAMP WHERE life_id=?",
            (state.phase.value, json.dumps(state.__dict__, default=str), state.active_goal,
             json.dumps(life.world.snapshot()), life.life_id),
        )
        self.db.commit()

    def _persist_life_event(self, life, event):
        import hashlib
        previous = self.db.execute(
            "SELECT event_hash FROM mug_life_runtime_events WHERE life_id=? ORDER BY sequence DESC LIMIT 1",
            (life.life_id,),
        ).fetchone()
        parent = previous["event_hash"] if previous else "GENESIS"
        body = {"event_id": event.event_id, "life_id": life.life_id, "phase": event.phase.value,
                "event_type": event.event_type, "payload": event.payload,
                "occurred_at": event.timestamp, "parent": parent}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        self.db.execute(
            "INSERT OR IGNORE INTO mug_life_runtime_events "
            "(event_id,life_id,phase,event_type,payload_json,occurred_at,parent_hash,event_hash) VALUES (?,?,?,?,?,?,?,?)",
            (event.event_id, life.life_id, event.phase.value, event.event_type,
             json.dumps(event.payload, sort_keys=True, default=str), event.timestamp,
             None if parent == "GENESIS" else parent, digest),
        )
        self.db.commit()
        return digest

    def verify_life_trace(self, life_id):
        import hashlib
        rows = self.db.execute("SELECT * FROM mug_life_runtime_events WHERE life_id=? ORDER BY sequence", (life_id,)).fetchall()
        previous = "GENESIS"
        failures = []
        for row in rows:
            body = {"event_id": row["event_id"], "life_id": row["life_id"], "phase": row["phase"],
                    "event_type": row["event_type"], "payload": json.loads(row["payload_json"]),
                    "occurred_at": row["occurred_at"], "parent": row["parent_hash"] or "GENESIS"}
            digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
            if digest != row["event_hash"] or (row["parent_hash"] or "GENESIS") != previous:
                failures.append(row["event_id"])
            previous = row["event_hash"]
        return {"life_id": life_id, "verified": not failures, "events": len(rows), "failures": failures}

    def run_cognitive_cycle(self, life_id, execute=False):
        life = self.load_digital_life(life_id)
        if life is None:
            raise KeyError(f"digital life not found: {life_id}")
        cycle = life.cognitive_cycle()
        life._event("cognitive_cycle", {"cycle_id": cycle.cycle_id, "authority": cycle.authority.__dict__, "intent": cycle.intent})
        self._persist_life_event(life, life.events[-1])
        execution = None
        if execute and cycle.authority.allowed and cycle.intent:
            action = {"plan_research": "research", "request_experiment": "benchmark",
                      "request_proof": "prove"}.get(cycle.intent.get("action"))
            if action:
                execution = self.create_research_action(
                    cycle.life_id, action, {"goal": cycle.goal, "cycle_id": cycle.cycle_id}
                )
        self.db.execute(
            "INSERT OR REPLACE INTO mug_life_cycles "
            "(cycle_id,life_id,cycle,phase,goal,intent_json,authority_json,reflection_json,execution_json) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (cycle.cycle_id, cycle.life_id, life.state.cycle, cycle.phase, cycle.goal,
             json.dumps(cycle.intent), json.dumps(cycle.authority.__dict__),
             json.dumps(cycle.reflection), json.dumps(execution)),
        )
        self.persist_life_state(life)
        self.db.commit()
        return {**cycle.__dict__, "authority": cycle.authority.__dict__, "execution": execution}

    def ingest_life_signal(self, life_id, payload):
        life=self.digital_lives.get(life_id) or self.create_digital_life(life_id)
        signal=SensorySignal(payload["signal_id"],payload.get("source","system"),SignalType(payload.get("type","observation")),
                             payload.get("content",{}),payload.get("salience",.5),payload.get("confidence",.5))
        life.ingest(signal)
        self.db.execute("INSERT OR REPLACE INTO mug_life_signals(signal_id,life_id,source,signal_type,content_json,salience,confidence) VALUES (?,?,?,?,?,?,?)",
            (signal.signal_id,life_id,signal.source,signal.type.value,json.dumps(signal.content),signal.salience,signal.confidence))
        for event in life.events[-1:]:
            self.db.execute("INSERT OR REPLACE INTO mug_life_events(event_id,life_id,phase,event_type,payload_json) VALUES (?,?,?,?,?)",
                (event.event_id,life_id,event.phase.value,event.event_type,json.dumps(event.payload)))
            self._persist_life_event(life, event)
        self.db.execute("UPDATE mug_digital_lives SET phase=?,state_json=?,goal=?,world_snapshot_json=?,updated_at=CURRENT_TIMESTAMP WHERE life_id=?",
            (life.state.phase.value,json.dumps(life.state.__dict__,default=str),life.state.active_goal,json.dumps(life.world.snapshot()),life_id))
        self.db.commit(); return life.status()
