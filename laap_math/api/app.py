from __future__ import annotations
import os
import json
from .service import ResearchAPIService
from ..research_execution import ResearchExecutionService
from ..research_swarm_v24 import ResearchSwarm, SwarmTaskPlanner, SwarmTaskState
from ..arena import GlobalResearchArena, ResearchParticipant, ParticipantKind, ResearchProblem, ProblemStatus, Contribution, ContributionKind, LiveResearchFeed, LiveEvent, SponsorshipLedger, Sponsorship, SponsorshipStatus, AwardRegistry, Award
from ..arena.leaderboard import Leaderboard
from ..technology import TechnologyLab, TechnologyStage
from ..research import AutonomousResearchEngine
from ..research.persistence import ResearchStore
from ..runtime.models import RuntimeStage
from ..runtime.jobs import JobStatus
from ..runtime.agents import project_agent_presence
from ..multimodal import OutputModality
from laap.multimodal_runtime.gateway import DigitalLifeDuplexGateway

def create_app(service: ResearchAPIService, intelligence=None, execution: ResearchExecutionService | None = None, mug=None, world=None, discovery=None, swarm: ResearchSwarm | None = None, arena: GlobalResearchArena | None = None, live: LiveResearchFeed | None = None, sponsorships: SponsorshipLedger | None = None, awards: AwardRegistry | None = None, autonomous: AutonomousResearchEngine | None = None, research_store: ResearchStore | None = None):
    try:
        from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
        from fastapi.middleware.cors import CORSMiddleware
    except ImportError as exc:
        raise RuntimeError("Install the web extra to run the production API") from exc
    autonomous = autonomous or AutonomousResearchEngine()
    research_store = research_store or ResearchStore(os.getenv("LAAP_RESEARCH_DB","data/mug_research.db"))
    app=FastAPI(title="LAAP Digital Life + Scientific Exploration OS",version="6.3.0",docs_url="/docs",redoc_url="/redoc")
    duplex_gateway = DigitalLifeDuplexGateway(research_store)
    cors_origins=[o.strip() for o in os.getenv("LAAP_CORS_ORIGINS","").split(",") if o.strip()]
    if cors_origins:
        app.add_middleware(CORSMiddleware,allow_origins=cors_origins,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
    @app.get("/health")
    async def health():
        h = research_store.runtime_health()
        return {"status":h.status,"version":h.version,"components":h.components,"invariants":h.invariants,"mug":mug is not None,"world":world is not None,"discovery":discovery is not None,"swarm":swarm is not None}
    @app.get("/ready")
    async def ready():
        h = research_store.runtime_health()
        return {"status":"ready" if h.status=="ready" else "degraded","version":h.version,
                "database":h.components.get("database"),"event_log":h.components.get("event_log"),
                "intelligence":intelligence is not None,"discovery":discovery is not None,"swarm":swarm is not None}
    @app.get("/api/v1/dashboard")
    async def dashboard():
        from .dashboard import dashboard_snapshot
        return dashboard_snapshot(service.graph,getattr(service,"memory",None))
    @app.get("/api/v1/applications")
    async def applications():
        from .application_translation import seed_application_engine, application_catalog, insight_catalog
        engine=seed_application_engine()
        engine.propose("app:proof-router","insight:formal-proof-search","AI proof router","Rank proof-search branches using verified structural heuristics","verified proof rate",0.20)
        engine.propose("app:complexity-scheduler","insight:complexity-structure","research scheduler","Route experiments using complexity-aware budgets","verified result / compute",0.12)
        return {"insights":insight_catalog(engine),"applications":application_catalog(engine),"stages":["discovery","mechanism","algorithm","benchmark","prototype","deployment"]}
    @app.get("/api/v1/media/capabilities")
    async def media_capabilities():
        from laap.multimodal_runtime import MediaFabric, MediaTelemetry
        return {"fabric":MediaFabric().capabilities(),"telemetry":MediaTelemetry().snapshot()}


    @app.post("/api/v1/research/discovery/cycles")
    async def start_discovery_cycle(payload: dict):
        required = ("cycle_id", "question_id", "statement", "observations", "gaps")
        if any(key not in payload for key in required):
            raise HTTPException(status_code=422, detail=f"required fields: {', '.join(required)}")
        try:
            return research_store.start_discovery_cycle(
                payload["cycle_id"], payload["question_id"], payload["statement"],
                list(payload["observations"]), list(payload["gaps"]),
                list(payload.get("domains") or []),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/v1/research/discovery/cycles")
    async def list_discovery_cycles(question_id: str | None = None, limit: int = 50):
        if limit < 1 or limit > 200:
            raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
        return research_store.discovery_cycles(question_id, limit)

    @app.post("/api/v1/research/autonomous/dispatch")
    async def dispatch_scientific_jobs(payload: dict | None = None):
        payload = payload or {}
        max_jobs = int(payload.get("max_jobs", 1))
        worker_id = str(payload.get("worker_id", "scientific-auto-worker"))
        try:
            return research_store.dispatch_scientific_jobs(max_jobs, worker_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/v1/research/learning")
    async def scientific_learning(cycle_id: str | None = None, hypothesis_id: str | None = None, limit: int = 100):
        if limit < 1 or limit > 200:
            raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
        return research_store.scientific_learning(cycle_id, hypothesis_id, limit)

    @app.get("/api/v1/research/workers")
    async def scientific_workers():
        return {
            "production": list(research_store.production_workers.kinds()),
            "reference": [kind.value for kind in research_store.execution_fabric.executors],
        }

    @app.post("/api/v1/research/jobs/{job_id}/execute-scientific")
    async def execute_scientific_job(job_id:str, worker_id:str="scientific-reference-worker"):
        try:
            return research_store.execute_scientific_job(job_id, worker_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="research job not found")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/v1/exploration/domains")
    async def exploration_domains():
        from ..exploration import all_profiles
        return {"domains":[{"domain":p.domain.value,"description":p.description,"methods":list(p.methods),"inputs":list(p.inputs),"outputs":list(p.outputs),"dependencies":[d.value for d in p.dependencies]} for p in all_profiles()]}

    @app.get("/api/v1/exploration/questions")
    async def exploration_questions(limit:int=Query(50,ge=1,le=500)):
        return {"questions":research_store.exploration_questions(limit)}

    @app.post("/api/v1/exploration/questions")
    async def create_exploration_question(payload:dict):
        try:
            q=research_store.create_exploration_question(payload["title"],payload["statement"],payload["domains"],payload.get("methods",["cross_domain"]),payload.get("priority",0.5),payload.get("parent_id"),payload.get("metadata"))
            return q.__dict__
        except (KeyError,ValueError) as exc:
            raise HTTPException(status_code=400,detail=str(exc)) from exc

    @app.post("/api/v1/exploration/questions/{question_id}/plan")
    async def plan_exploration(question_id:str):
        try:
            return research_store.plan_exploration(question_id).__dict__
        except KeyError:
            raise HTTPException(status_code=404,detail="research question not found")

    @app.get("/api/v1/exploration/plans")
    async def exploration_plans(question_id:str|None=None,limit:int=Query(50,ge=1,le=500)):
        return {"plans":research_store.exploration_plans(question_id,limit)}

    @app.get("/api/v1/technology/catalog")
    async def technology_catalog():
        from .application_translation import seed_application_engine
        lab = TechnologyLab()
        mechanisms = []
        hypotheses = []
        engine = seed_application_engine()
        for insight in engine.insights.values():
            mechanism = lab.mechanism_from_insight(insight)
            mechanisms.append(mechanism.__dict__)
            target = "AI proof router" if "proof" in insight.insight_id else "research scheduler"
            metric = "verified proof rate" if "proof" in insight.insight_id else "verified result / compute"
            hypothesis = lab.propose_algorithm(
                mechanism.mechanism_id, target, "baseline-v1", metric,
                0.20 if "proof" in insight.insight_id else 0.12, 0.20
            )
            hypotheses.append(hypothesis.__dict__)
        return {
            "stages": [s.value for s in TechnologyStage],
            "mechanisms": mechanisms,
            "hypotheses": hypotheses,
            "cycles": [],
        }

    @app.get("/api/v1/technology/capability")
    async def technology_capability():
        return {
            "status": "awaiting_benchmarks",
            "measured_deltas": [],
            "rule": "No performance gain is reported until reproducible benchmark evidence is recorded.",
        }

    @app.get("/api/v1/client/capabilities")
    async def client_capabilities():
        return {"version":"laap.client.v1","transport":{"websocket":True,"semantic_events":True,"raw_media_transport":False},"input":["text","microphone","camera","screen","touch","sensor","system"],"output":["text","speech","animation","image","video","ui","audio","structured"],"compiled_ir":["ui","motion","audio","scene"],"duplex":{"interrupt":True,"backpressure":True}}

    @app.websocket("/api/v1/life/{life_id}/duplex")
    async def life_duplex(websocket: WebSocket, life_id: str):
        await websocket.accept()
        session = await duplex_gateway.connect(life_id)
        sender_task = None
        try:
            import asyncio
            async def sender():
                while session.state.value != "closed":
                    event = await session.next_event()
                    await websocket.send_json(event)
            sender_task = asyncio.create_task(sender())
            while True:
                message = await websocket.receive_json()
                if message.get("event") == "interrupt":
                    await session.interrupt(message.get("reason", "user"))
                    continue
                if message.get("event") == "close":
                    break
                await duplex_gateway.handle_input(life_id, session, message)
        except WebSocketDisconnect:
            pass
        finally:
            await duplex_gateway.disconnect(session)
            if sender_task:
                sender_task.cancel()

    @app.get("/api/v1/multimodal/capabilities")
    async def multimodal_capabilities():
        return research_store.multimodal.capabilities()

    @app.post("/api/v1/life/{life_id}/output")
    async def life_multimodal_output(life_id: str, payload: dict):
        try:
            return research_store.create_multimodal_output(
                life_id,
                payload.get("content", ""),
                payload.get("modalities", ["text"]),
                locale=payload.get("locale", "zh-CN"),
                voice=payload.get("voice"),
                style=payload.get("style"),
                target=payload.get("target", "user"),
                metadata=payload.get("metadata"),
                request_id=payload.get("request_id"),
            )
        except (ValueError, PermissionError, LookupError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/v1/life/{life_id}/output")
    async def life_multimodal_output_history(life_id: str, limit: int = Query(50, ge=1, le=200)):
        return {"outputs": research_store.multimodal_output_history(life_id, limit)}

    @app.post("/api/v1/life")
    async def create_digital_life(payload:dict):
        return research_store.create_digital_life(payload["life_id"]).status()

    @app.get("/api/v1/life/{life_id}")
    async def digital_life_status(life_id:str):
        life=research_store.get_digital_life(life_id)
        if not life: raise HTTPException(status_code=404,detail="digital life not found")
        return life.status()

    @app.post("/api/v1/life/{life_id}/signals")
    async def ingest_life_signal(life_id:str,payload:dict):
        try: return research_store.ingest_life_signal(life_id,payload)
        except (KeyError,ValueError) as exc: raise HTTPException(status_code=400,detail=str(exc))

    @app.post("/api/v1/life/{life_id}/goal")
    async def set_life_goal(life_id:str,payload:dict):
        life=research_store.get_digital_life(life_id)
        if not life: raise HTTPException(status_code=404,detail="digital life not found")
        life.set_goal(payload["goal"]); return life.status()


    @app.post("/api/v1/life/{life_id}/goals")
    async def create_life_goal(life_id: str, payload: dict):
        try:
            return research_store.add_life_goal(
                life_id, payload["title"], payload.get("level", 1),
                payload.get("parent_id"), payload.get("priority", 0.5),
            )
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v1/life/{life_id}/research-cycles")
    async def start_life_research_cycle(life_id: str, payload: dict | None = None):
        payload = payload or {}
        try:
            return research_store.run_life_research_cycle(
                life_id, payload.get("parent_cycle_id"),
                int(payload.get("max_depth", 3)),
            )
        except KeyError:
            raise HTTPException(status_code=404, detail="digital life not found")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/v1/life/{life_id}/research-cycles")
    async def list_life_research_cycles(life_id: str, limit: int = Query(50, ge=1, le=200)):
        return {"cycles": research_store.life_discovery_history(life_id, limit)}

    @app.post("/api/v1/life/{life_id}/deliberate")
    async def deliberate_life(life_id:str):
        life=research_store.get_digital_life(life_id)
        if not life: raise HTTPException(status_code=404,detail="digital life not found")
        intent=life.deliberate(); return intent.__dict__ if intent else {"intent":None}

    @app.post("/api/v1/life/{life_id}/step")
    async def life_step(life_id:str):
        life=research_store.get_digital_life(life_id)
        if not life: raise HTTPException(status_code=404,detail="digital life not found")
        intent=life.step(); research_store.save_life_cognition(life)
        return {"intent":intent.__dict__ if intent else None,"status":life.status()}

    @app.get("/api/v1/life/{life_id}/reflection")
    async def life_reflection(life_id:str):
        life=research_store.get_digital_life(life_id)
        if not life: raise HTTPException(status_code=404,detail="digital life not found")
        return life.reflect()

    @app.post("/api/v1/evidence/kernel/v2/certify")
    async def certify_evidence_v2(evidence:dict):
        return research_store.certify_evidence_v2(evidence).__dict__

    @app.post("/api/v1/research/memory")
    async def remember_research(payload:dict):
        from ..science_brain import MemoryItem
        item=MemoryItem(payload["memory_id"],payload["kind"],payload["content"],payload.get("confidence",0),
                        tuple(payload.get("evidence_ids",[])),tuple(payload.get("tags",[])),payload.get("metadata",{}))
        return research_store.remember_research(item).__dict__

    @app.get("/api/v1/research/memory")
    async def recall_research(kind:str|None=None, tag:str|None=None, limit:int=Query(100,ge=1,le=500)):
        return {"items":[x.__dict__ for x in research_store.science_memory.recall(kind,tag,limit)]}

    @app.post("/api/v1/research/causal/nodes")
    async def add_causal_node(payload:dict):
        return research_store.causal_graph.add_node(payload["node_id"],payload["kind"],payload.get("label"),payload.get("metadata"))

    @app.post("/api/v1/research/causal/edges")
    async def add_causal_edge(payload:dict):
        try:
            edge=research_store.causal_graph.add_edge(payload["source_id"],payload["target_id"],payload["relation"],payload.get("confidence",0),payload.get("evidence_ids",[]))
            research_store.add_causal_edge(edge); return edge.__dict__
        except (KeyError,ValueError) as exc: raise HTTPException(status_code=400,detail=str(exc))

    @app.get("/api/v1/research/causal/{node_id}")
    async def explain_causal(node_id:str):
        return research_store.causal_graph.explain(node_id)

    @app.post("/api/v1/research/hypotheses/generate")
    async def generate_hypotheses(payload:dict):
        hypotheses=research_store.hypothesis_engine.generate(payload["problem_id"],payload.get("observations",[]),payload.get("gaps",[]),payload.get("memory_ids",[]))
        for h in hypotheses: research_store.save_hypothesis(payload["problem_id"],h)
        return {"hypotheses":[h.__dict__ for h in hypotheses]}

    @app.post("/api/v1/research/swarm/plan")
    async def plan_research_swarm(payload:dict):
        try:
            tasks=research_store.plan_swarm(payload["hypothesis"])
            return {"tasks":[t.__dict__ for t in tasks]}
        except (KeyError,ValueError) as exc: raise HTTPException(status_code=400,detail=str(exc))

    @app.get("/api/v1/mug/universe/3d")
    async def mug_universe_3d(limit:int=Query(180,ge=1,le=1000)):
        rows=research_store.db.execute("SELECT node_id AS id, 'capability' AS kind, node_id AS label, confidence AS importance FROM mug_capability_ledger ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        nodes=research_store.universe.project([dict(x) for x in rows])
        return {"nodes":[n.__dict__ for n in nodes],"coordinate_system":"deterministic","renderer":"WebGL/Three.js"}

    @app.post("/api/v1/scholars")
    async def register_scholar(scholar:dict):
        from ..scholar import ScholarProfile, ScholarRole
        roles=tuple(ScholarRole(x) for x in scholar.get("roles",["researcher"]))
        return research_store.save_scholar(ScholarProfile(
            scholar["scholar_id"], scholar["name"], scholar.get("affiliation",""),
            tuple(scholar.get("fields",[])), roles, scholar.get("agent_id")
        )).__dict__

    @app.post("/api/v1/scholars/manuscripts")
    async def create_manuscript(manuscript:dict):
        from ..scholar import Manuscript
        m=Manuscript(manuscript["manuscript_id"], manuscript["title"], manuscript["abstract"],
                     manuscript.get("sections",{}), tuple(manuscript.get("evidence_ids",[])),
                     authors=tuple(manuscript.get("authors",[])), keywords=tuple(manuscript.get("keywords",[])))
        return research_store.save_manuscript(m).__dict__

    @app.post("/api/v1/scholars/manuscripts/{manuscript_id}/advance")
    async def advance_manuscript(manuscript_id:str, target:str):
        try:
            return research_store.advance_manuscript(manuscript_id,target).__dict__
        except (KeyError,ValueError) as exc:
            raise HTTPException(status_code=400,detail=str(exc))

    @app.get("/api/v1/scholars/manuscripts/{manuscript_id}/latex")
    async def manuscript_latex(manuscript_id:str):
        from ..scholar import Manuscript, Formula, ManuscriptStatus
        m=research_store.scholar.manuscripts.get(manuscript_id)
        if not m: raise HTTPException(status_code=404,detail="manuscript not found")
        return {"manuscript_id":manuscript_id,"latex":research_store.scholar.publication.render_latex(m),
                "package_digest":research_store.scholar.publication.package_digest(m)}

    @app.post("/api/v1/scholars/impact")
    async def assess_research_impact(payload:dict):
        result=research_store.scholar.impact.assess(payload["discovery_id"],
            novelty=payload.get("novelty",0), evidence_strength=payload.get("evidence_strength",0),
            reproducibility=payload.get("reproducibility",0), theoretical_relevance=payload.get("theoretical_relevance",0),
            algorithmic_relevance=payload.get("algorithmic_relevance",0),
            affected_fields=payload.get("affected_fields",[]), risks=payload.get("risks",[]))
        directions=research_store.scholar.impact.directions(result)
        return {"assessment":result.__dict__,"directions":[{"title":x[0],"priority":x[1],"rationale":x[2],"falsifier":x[3],"expected_impact":x[4]} for x in directions]}

    @app.post("/api/v1/research/actions")
    async def create_research_action(node_id:str, action:str, payload:dict|None=None, idempotency_key:str|None=None):
        allowed={"explore","prove","research","benchmark","verify"}
        action=action.strip().lower()
        if action not in allowed:
            raise HTTPException(status_code=400,detail={"code":"invalid_action","allowed":sorted(allowed)})
        return research_store.create_research_action(node_id, action, payload, idempotency_key)

    @app.post("/api/v1/evidence/kernel/verify")
    async def verify_evidence_kernel(evidence:dict):
        result=research_store.verify_evidence_kernel(evidence)
        return result.__dict__

    @app.get("/api/v1/capability/ledger")
    async def capability_ledger(node_id:str|None=None, limit:int=Query(100,ge=1,le=500)):
        return {"entries":research_store.capability_ledger_history(node_id,limit)}

    @app.get("/api/v1/capability/history")
    async def capability_history(node_id:str|None=None, limit:int=Query(50,ge=1,le=200)):
        rows=research_store.capability_history(node_id,limit)
        for row in rows:
            row["evidence_refs"]=json.loads(row.pop("evidence_refs_json","[]"))
        return {"snapshots":rows}

    @app.post("/api/v1/research/actions/{job_id}/execute")
    async def execute_research_action(job_id:str, worker_id:str="local-research-worker"):
        row=research_store.db.execute("SELECT status FROM mug_research_jobs WHERE job_id=?",(job_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404,detail="research job not found")
        if row["status"] not in {JobStatus.QUEUED.value,JobStatus.RUNNING.value}:
            raise HTTPException(status_code=409,detail="research job is not executable")
        result=await research_store.execute_domain_action(job_id, worker_id)
        if result is None:
            raise HTTPException(status_code=409,detail="job was not claimed")
        return result

    @app.get("/api/v1/research/evidence/{evidence_id}")
    async def research_evidence(evidence_id:str):
        decisions=research_store.evidence_decisions(evidence_id,100)
        if not decisions:
            raise HTTPException(status_code=404,detail="evidence not found")
        return {"evidence_id":evidence_id,"decisions":decisions}

    @app.post("/api/v1/research/evidence/{evidence_id}/verify")
    async def verify_research_evidence(evidence_id:str):
        decisions=research_store.evidence_decisions(evidence_id,1)
        if not decisions:
            raise HTTPException(status_code=404,detail="evidence not found")
        return decisions[0]

    @app.get("/api/v1/research/provenance")
    async def research_provenance(node_id:str|None=None, limit:int=Query(100,ge=1,le=500)):
        rows=research_store.provenance_history(node_id,limit)
        for row in rows:
            row["metadata"]=json.loads(row.pop("metadata_json","{}"))
        return {"provenance":rows}

    @app.get("/api/v1/metrics")
    async def metrics():
        return research_store.metrics_snapshot()

    @app.get("/api/v1/research/jobs")
    async def research_jobs(limit:int=Query(50,ge=1,le=200)):
        rows=research_store.db.execute("SELECT * FROM mug_research_jobs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return {"jobs":[dict(x) for x in rows]}

    @app.post("/api/v1/research/jobs")
    async def create_research_job(experiment_id:str,payload:str,idempotency_key:str,max_attempts:int=Query(3,ge=1,le=10)):
        try:
            data=json.loads(payload)
            job=research_store.jobs.enqueue(experiment_id,data,idempotency_key,max_attempts)
            research_store.metrics.metrics.jobs_enqueued += 1
            research_store.emit("research.job.queued",RuntimeStage.EXPERIMENT,job.job_id,{"experiment_id":experiment_id,"idempotency_key":idempotency_key})
            return job.__dict__
        except (ValueError,json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400,detail=str(exc)) from exc

    @app.post("/api/v1/research/jobs/{job_id}/claim")
    async def claim_research_job(job_id:str,worker_id:str,lease_seconds:int=Query(300,ge=1,le=3600)):
        try:
            job=research_store.jobs.get(job_id)
            if job.status not in (JobStatus.QUEUED,JobStatus.RUNNING):
                raise HTTPException(status_code=409,detail="job is not claimable")
            claimed=research_store.jobs.claim(worker_id,lease_seconds,job_id)
            if claimed is None or claimed.job_id!=job_id:
                raise HTTPException(status_code=409,detail="job was claimed by another worker")
            research_store.emit("research.job.claimed",RuntimeStage.EXPERIMENT,job_id,{"worker_id":worker_id})
            return claimed.__dict__
        except KeyError:
            raise HTTPException(status_code=404,detail="research job not found")

    @app.get("/api/v1/research/agents")
    async def research_agents(limit:int=Query(100,ge=1,le=500)):
        events = research_store.events.recent(limit)
        from ..runtime.models import ResearchEvent
        projected = []
        for row in events:
            try:
                projected.append(ResearchEvent(row["event_id"],row["event_type"],RuntimeStage(row["stage"]),row["subject_id"],json.loads(row["payload_json"]),row["occurred_at"],row["trace_id"],row.get("parent_event_id")))
            except (KeyError,ValueError,json.JSONDecodeError):
                continue
        return {"agents":[a.__dict__ for a in project_agent_presence(projected)]}

    @app.get("/api/v1/runtime/events")
    async def runtime_events(limit:int=Query(50,ge=1,le=200)):
        return {"events":research_store.events.recent(limit)}

    @app.get("/api/v1/runtime/status")
    async def runtime_status():
        h = research_store.runtime_health()
        return {"version":h.version,"status":h.status,"components":h.components,"invariants":h.invariants}

    @app.get("/api/v1/runtime/traces/{trace_id}")
    async def runtime_trace(trace_id:str, limit:int=Query(100,ge=1,le=1000)):
        return {"trace_id":trace_id,"events":research_store.trace(trace_id,limit)}

    @app.get("/api/v1/runtime/traces/{trace_id}/verify")
    async def verify_runtime_trace(trace_id:str):
        return research_store.events.verify_trace(trace_id)

    @app.post("/api/v1/runtime/events")
    async def runtime_event(event_type:str, stage:str, subject_id:str, payload:str, trace_id:str|None=None):
        try:
            stage_value=RuntimeStage(stage)
            data=json.loads(payload)
            event,digest=research_store.emit(event_type,stage_value,subject_id,data,trace_id)
            return {"event":event.__dict__,"event_hash":digest}
        except (ValueError,json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400,detail=str(exc)) from exc

    @app.get("/api/v1/rsi/status")
    async def rsi_status():
        return {"status":"ready","loop":["problem","hypothesis","experiment","verification","evidence","improvement","capability_delta","next_cycle"],"gates":{"evidence_required":True,"max_risk":0.35,"weights_mutation":False,"production_mutation":False}}
    @app.get("/api/v1/research/autonomous/status")
    async def autonomous_status():
        return {"version":"2.12","engine":"ready","database":research_store.stats(),"gates":{"network":False,"production_mutation":False,"evidence_required":True}}

    @app.get("/api/v1/research/autonomous/runs")
    async def autonomous_runs(limit:int=Query(50,ge=1,le=200)):
        return {"runs":research_store.list_runs(limit)}

    @app.post("/api/v1/research/autonomous/plans")
    async def autonomous_plan(problem_id:str,hypothesis_id:str,benchmark_id:str,metric:str,objective:str,seeds:str="11,23,47,89,131",budget_seconds:int=300,budget_tokens:int=32000):
        try:
            seed_values=tuple(int(x) for x in seeds.split(",") if x.strip())
            plan=autonomous.agent.propose(problem_id,hypothesis_id,benchmark_id,metric,objective,seed_values)
            plan=type(plan)(plan.experiment_id,plan.problem_id,plan.hypothesis_id,plan.benchmark_id,plan.metric,plan.seeds,budget_seconds,budget_tokens,plan.objective,plan.constraints)
            research_store.save_plan(plan)
            return plan.__dict__
        except (ValueError,TypeError) as exc:
            raise HTTPException(status_code=400,detail=str(exc)) from exc

    @app.get("/api/v1/entities/{entity_id}")
    async def entity(entity_id:str):
        value=service.entity(entity_id)
        if value is None: raise HTTPException(status_code=404,detail="entity not found")
        return value
    @app.get("/api/v1/search")
    async def search(q:str,limit:int=Query(20,ge=1,le=100)):
        from .schemas import SearchRequest
        return service.search(SearchRequest(q,limit)).__dict__
    @app.post("/api/v1/research/sessions")
    async def create_research_session(subject_id:str):
        if execution is None: raise HTTPException(status_code=503,detail="research execution is not configured")
        try: return execution.create_session(subject_id).__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.get("/api/v1/research/jobs/{job_id}")
    async def research_job(job_id:str):
        if execution is None: raise HTTPException(status_code=503,detail="research execution is not configured")
        job=execution.store.get_job(job_id)
        if job is None: raise HTTPException(status_code=404,detail="research job not found")
        return job.__dict__
    @app.post("/api/v1/research/sessions/{session_id}/jobs")
    async def enqueue_research_job(session_id:str,q:str):
        if execution is None: raise HTTPException(status_code=503,detail="research execution is not configured")
        try: return execution.enqueue(session_id,q).__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.get("/api/v1/discovery/frontier")
    async def discovery_frontier(limit:int=Query(50,ge=1,le=1000)):
        if discovery is None: raise HTTPException(status_code=503,detail="discovery engine is not configured")
        return {"candidates":[c.__dict__ for c in discovery.frontier(limit)]}
    @app.get("/api/v1/discovery/candidates/{candidate_id}")
    async def discovery_candidate(candidate_id:str):
        if discovery is None: raise HTTPException(status_code=503,detail="discovery engine is not configured")
        c=discovery.candidates.get(candidate_id)
        if c is None: raise HTTPException(status_code=404,detail="discovery candidate not found")
        return c.__dict__
    @app.post("/api/v1/discovery/candidates/{candidate_id}/triage")
    async def triage_candidate(candidate_id:str,action:str,rationale:str,evidence_ids:str="",actor:str="api"):
        if discovery is None: raise HTTPException(status_code=503,detail="discovery engine is not configured")
        try:
            ids=tuple(x for x in evidence_ids.split(",") if x)
            return discovery.triage(candidate_id,action,rationale,ids,actor).__dict__
        except KeyError: raise HTTPException(status_code=404,detail="discovery candidate not found")
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.post("/api/v1/swarm/runs")
    async def create_swarm_run(run_id:str,objective:str):
        if swarm is None: raise HTTPException(status_code=503,detail="research swarm is not configured")
        try:
            tasks=SwarmTaskPlanner().build(run_id,objective)
            for task in tasks: swarm.add_task(task)
            return {"run_id":run_id,"objective":objective,"tasks":[t.__dict__ for t in tasks]}
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
        except RuntimeError as exc: raise HTTPException(status_code=409,detail=str(exc)) from exc
    @app.get("/api/v1/swarm/runs/{run_id}")
    async def swarm_run(run_id:str):
        if swarm is None: raise HTTPException(status_code=503,detail="research swarm is not configured")
        tasks=[t for t in swarm.tasks.values() if t.run_id==run_id]
        if not tasks: raise HTTPException(status_code=404,detail="swarm run not found")
        return swarm.result(run_id,tasks[0].objective.split("\n",1)[0]).__dict__
    @app.get("/api/v1/swarm/runs/{run_id}/tasks")
    async def swarm_tasks(run_id:str):
        if swarm is None: raise HTTPException(status_code=503,detail="research swarm is not configured")
        tasks=[t for t in swarm.tasks.values() if t.run_id==run_id]
        if not tasks: raise HTTPException(status_code=404,detail="swarm run not found")
        return {"tasks":[t.__dict__ for t in sorted(tasks,key=lambda x:x.task_id)]}
    @app.post("/api/v1/swarm/tasks/{task_id}/claim")
    async def claim_swarm_task(task_id:str,owner:str="api",ttl_seconds:int=Query(300,ge=1,le=3600)):
        if swarm is None: raise HTTPException(status_code=503,detail="research swarm is not configured")
        task=swarm.tasks.get(task_id)
        if task is None: raise HTTPException(status_code=404,detail="swarm task not found")
        if task.state not in (SwarmTaskState.PROPOSED,SwarmTaskState.READY): raise HTTPException(status_code=409,detail="swarm task is not claimable")
        lease=swarm.leases.acquire(task.role,task.objective,task.task_id,owner,ttl_seconds)
        if lease is None: raise HTTPException(status_code=409,detail="task fingerprint already leased")
        return lease.__dict__
    @app.get("/api/v1/arena/problems")
    async def arena_problems(status:str|None=None):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        values=arena.problems.values()
        if status is not None:
            try: wanted=ProblemStatus(status)
            except ValueError as exc: raise HTTPException(status_code=400,detail="invalid problem status") from exc
            values=(p for p in values if p.status is wanted)
        return {"problems":[p.__dict__ for p in values]}
    @app.post("/api/v1/arena/problems")
    async def arena_publish_problem(problem_id:str,title:str,statement:str,domain:str,difficulty:float=Query(0.5,ge=0,le=1),bounty_cents:int=Query(0,ge=0),verification_contract:str="review",canonical_ref:str|None=None):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        try:
            p=ResearchProblem(problem_id,title,statement,domain,ProblemStatus.OPEN,difficulty,bounty_cents,verification_contract,canonical_ref)
            arena.publish_problem(p); return p.__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.post("/api/v1/arena/problems/{problem_id}/activate")
    async def arena_activate_problem(problem_id:str):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        try: return arena.activate(problem_id).__dict__
        except KeyError: raise HTTPException(status_code=404,detail="problem not found")
        except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc)) from exc
    @app.post("/api/v1/arena/problems/{problem_id}/contributions")
    async def arena_submit_contribution(problem_id:str,contribution_id:str,author_id:str,kind:str,content_hash:str,parent_ids:str="",score:float=0.0):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        try:
            c=Contribution(contribution_id,problem_id,author_id,ContributionKind(kind),content_hash, parent_ids=tuple(x for x in parent_ids.split(",") if x), score=score)
            arena.submit(c); return c.__dict__
        except KeyError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.post("/api/v1/arena/contributions/{contribution_id}/verify")
    async def arena_verify_contribution(contribution_id:str,verification_ref:str,score:float=0.0):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        try: return arena.verify_contribution(contribution_id,verification_ref,score).__dict__
        except KeyError: raise HTTPException(status_code=404,detail="contribution not found")
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.get("/api/v1/arena/leaderboard")
    async def arena_leaderboard():
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        return {"entries":[e.__dict__ for e in Leaderboard().from_arena(arena)]}
    @app.get("/api/v1/arena/participants")
    async def arena_participants():
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        return {"participants":[p.__dict__ for p in sorted(arena.participants.values(),key=lambda x:x.participant_id)]}
    @app.post("/api/v1/arena/participants")
    async def arena_register_participant(participant_id:str,display_name:str,kind:str,country_code:str|None=None):
        if arena is None: raise HTTPException(status_code=503,detail="research arena is not configured")
        try:
            p=ResearchParticipant(participant_id,display_name,ParticipantKind(kind),country_code)
            arena.register_participant(p); return p.__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.get("/api/v1/arena/live/{problem_id}")
    async def arena_live(problem_id:str,limit:int=Query(50,ge=1,le=500)):
        if live is None: raise HTTPException(status_code=503,detail="live research feed is not configured")
        return {"events":[e.__dict__ for e in live.tail(problem_id,limit)]}
    @app.post("/api/v1/arena/live/{problem_id}")
    async def arena_publish_live(problem_id:str,event_id:str,actor_id:str,kind:str,sequence:int,payload:dict|None=None):
        if live is None: raise HTTPException(status_code=503,detail="live research feed is not configured")
        try:
            e=LiveEvent(event_id,problem_id,actor_id,sequence,kind,payload or {}); live.publish(e); return e.__dict__
        except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc)) from exc
    @app.get("/api/v1/arena/sponsorships")
    async def arena_sponsorships():
        if sponsorships is None: raise HTTPException(status_code=503,detail="sponsorship ledger is not configured")
        return {"sponsorships":[s.__dict__ for s in sponsorships.records.values()]}
    @app.post("/api/v1/arena/sponsorships")
    async def arena_pledge(sponsorship_id:str,problem_id:str,sponsor_id:str,amount_cents:int):
        if sponsorships is None: raise HTTPException(status_code=503,detail="sponsorship ledger is not configured")
        try:
            s=Sponsorship(sponsorship_id,problem_id,sponsor_id,amount_cents); sponsorships.pledge(s); return s.__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.post("/api/v1/arena/sponsorships/{sponsorship_id}/transition")
    async def arena_sponsorship_transition(sponsorship_id:str,status:str):
        if sponsorships is None: raise HTTPException(status_code=503,detail="sponsorship ledger is not configured")
        try: return sponsorships.transition(sponsorship_id,SponsorshipStatus(status)).__dict__
        except KeyError: raise HTTPException(status_code=404,detail="sponsorship not found")
        except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc)) from exc
    @app.get("/api/v1/arena/awards")
    async def arena_awards(year:int|None=None):
        if awards is None: raise HTTPException(status_code=503,detail="award registry is not configured")
        values=tuple(awards.awards.values()) if year is None else awards.by_year(year)
        return {"awards":[a.__dict__ for a in values]}
    @app.post("/api/v1/arena/awards/nominations")
    async def arena_nominate_award(award_id:str,title:str,year:int,recipient_ids:str,evidence_refs:str):
        if awards is None: raise HTTPException(status_code=503,detail="award registry is not configured")
        try:
            a=Award(award_id,title,year,tuple(x for x in recipient_ids.split(",") if x),tuple(x for x in evidence_refs.split(",") if x))
            awards.nominate(a); return a.__dict__
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc

    @app.get("/api/v1/mug/universe")
    async def mug_universe(limit:int=Query(240,ge=1,le=1000)):
        if mug is None: raise HTTPException(status_code=503,detail="MUG is not configured")
        nodes=sorted(mug.nodes.values(),key=lambda n:n.node_id)[:limit]
        node_ids={n.node_id for n in nodes}
        edges=[e for e in mug.edges if e.source in node_ids and e.target in node_ids][:limit*3]
        return {"nodes":[{"node_id":n.node_id,"kind":n.kind.value,"label":n.label,"canonical_id":n.canonical_id,"status":n.status,"revision":n.revision} for n in nodes],"edges":[{"source":e.source,"target":e.target,"kind":e.kind.value,"weight":e.weight,"revision":e.revision} for e in edges]}

    @app.get("/api/v1/mug/nodes/{node_id}/world")
    async def mug_node_world(node_id:str, event_limit:int=Query(12,ge=1,le=50)):
        if mug is None:
            raise HTTPException(status_code=503,detail="MUG is not configured")
        node=mug.nodes.get(node_id)
        if node is None:
            raise HTTPException(status_code=404,detail="MUG node not found")
        related_edges=[e for e in mug.edges if e.source==node_id or e.target==node_id]
        related_ids={e.target if e.source==node_id else e.source for e in related_edges}
        related_nodes=[mug.nodes[x] for x in related_ids if x in mug.nodes]
        events=research_store.events.recent(event_limit)
        related_events=[e for e in events if e.get("subject_id")==node_id or e.get("subject_id")==getattr(node,"canonical_id",None)]
        agent_rows=[a.__dict__ for a in project_agent_presence(events) if a.subject_id in {node_id,getattr(node,"canonical_id",None)}]
        verified=sum(1 for e in related_events if "verified" in e.get("event_type","").lower() or e.get("stage")=="evidence")
        failed=sum(1 for e in related_events if "failed" in e.get("event_type","").lower() or "rejected" in e.get("event_type","").lower())
        try:
            catalog=await technology_capability()
            deltas=catalog.get("measured_deltas",[])
            best=max((float(x.get("relative_delta",0.0)) for x in deltas),default=None)
            tech={"hypotheses":0,"benchmarks":0,"measured_deltas":len(deltas),"best_delta":best,"status":catalog.get("status","awaiting_benchmarks")}
        except Exception:
            tech={"hypotheses":0,"benchmarks":0,"measured_deltas":0,"best_delta":None,"status":"awaiting_benchmarks"}
        cap=research_store.capability_history(node_id,20)
        prov=research_store.provenance_history(node_id,40)
        for row in cap: row["evidence_refs"]=json.loads(row.pop("evidence_refs_json","[]"))
        for row in prov: row["metadata"]=json.loads(row.pop("metadata_json","{}"))
        return {"node":{"node_id":node.node_id,"kind":node.kind.value,"label":node.label,"canonical_id":node.canonical_id,"status":node.status,"revision":node.revision},"relations":{"nodes":[{"node_id":n.node_id,"kind":n.kind.value,"label":n.label,"canonical_id":n.canonical_id,"status":n.status,"revision":n.revision} for n in related_nodes],"edges":[{"source":e.source,"target":e.target,"kind":e.kind.value,"weight":e.weight,"revision":e.revision} for e in related_edges]},"research":{"events":related_events,"agents":agent_rows},"proof":{"formal_status":"Evidence-linked verification state","verified":verified,"failed":failed},"technology":tech,"capability":cap,"provenance":prov}

    @app.get("/api/v1/mug/snapshot")
    async def mug_snapshot(graph_revision:str="live"):
        if mug is None: raise HTTPException(status_code=503,detail="MUG is not configured")
        from ..mug_snapshot import snapshot_graph
        return snapshot_graph(mug,graph_revision).__dict__
    @app.get("/api/v1/mug/tile")
    async def mug_tile(center:str,depth:int=Query(1,ge=0,le=3),limit:int=Query(200,ge=1,le=500)):
        if mug is None: raise HTTPException(status_code=503,detail="MUG is not configured")
        from ..mug_visualization import build_mug_tile
        try: tile=build_mug_tile(mug,center,depth,limit)
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
        return {"center":tile.center,"depth":tile.depth,"nodes":list(tile.nodes),"edges":list(tile.edges)}
    @app.get("/api/v1/mug/world/{node_id}")
    async def mug_world(node_id:str,depth:int=Query(1,ge=0,le=3),limit:int=Query(100,ge=1,le=500)):
        if world is None: raise HTTPException(status_code=503,detail="MUG research world is not configured")
        state=world.state(node_id,depth,limit)
        if state is None: raise HTTPException(status_code=404,detail="MUG node not found")
        return {"node":state.node.__dict__,"neighbors":[n.__dict__ for n in state.neighbors],"edges":[e.__dict__ for e in state.edges],"evidence":[e.__dict__ for e in state.evidence]}
    @app.get("/api/v1/mug/theorems/{theorem_id}/proof-context")
    async def proof_context(theorem_id:str,limit:int=Query(100,ge=1,le=500)):
        if world is None: raise HTTPException(status_code=503,detail="MUG research world is not configured")
        state=world.proof_context(theorem_id,limit)
        if state is None: raise HTTPException(status_code=404,detail="theorem not found")
        return {"node":state.node.__dict__,"neighbors":[n.__dict__ for n in state.neighbors],"edges":[e.__dict__ for e in state.edges],"evidence":[e.__dict__ for e in state.evidence]}
    @app.get("/api/v1/mug/conjectures/{conjecture_id}")
    async def conjecture_context(conjecture_id:str,limit:int=Query(100,ge=1,le=500)):
        if world is None: raise HTTPException(status_code=503,detail="MUG research world is not configured")
        state=world.conjecture_context(conjecture_id,limit)
        if state is None: raise HTTPException(status_code=404,detail="conjecture not found")
        return {"node":state.node.__dict__,"neighbors":[n.__dict__ for n in state.neighbors],"edges":[e.__dict__ for e in state.edges],"evidence":[e.__dict__ for e in state.evidence]}
    @app.get("/api/v1/research/context")
    async def research_context(q:str,limit:int=Query(8,ge=1,le=50),depth:int=Query(1,ge=0,le=3),formal_limit:int=Query(8,ge=0,le=50)):
        if intelligence is None: raise HTTPException(status_code=503,detail="research intelligence is not configured")
        try: context=intelligence.build_context(q,limit,depth,formal_limit)
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
        return {"query":context.query,"primary":list(context.primary),"graph_edges":list(context.graph_edges),"formal_declarations":list(context.formal_declarations),"sources":[s.__dict__ for s in context.sources],"warnings":list(context.warnings)}
    @app.get("/api/v1/graph/{canonical_id}/neighbors")
    async def neighbors(canonical_id:str,depth:int=Query(1,ge=0,le=3)):
        if intelligence is None: raise HTTPException(status_code=503,detail="graph intelligence is not configured")
        try: return {"canonical_id":canonical_id,"depth":depth,"edges":intelligence.graph_service.neighborhood(canonical_id,depth)}
        except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
    @app.post("/api/v1/life/{life_id}/cognitive-cycle")
    async def life_cognitive_cycle(life_id: str, execute: bool = False):
        try:
            result = research_store.run_cognitive_cycle(life_id, execute=execute)
            return result
        except KeyError:
            raise HTTPException(status_code=404, detail="digital life not found")

    @app.get("/api/v1/life/{life_id}/trace/verify")
    async def life_trace_verify(life_id: str):
        if research_store.get_digital_life(life_id) is None:
            if research_store.load_digital_life(life_id) is None:
                raise HTTPException(status_code=404, detail="digital life not found")
        return research_store.verify_life_trace(life_id)

    @app.post("/api/v1/life/{life_id}/restore")
    async def life_restore(life_id: str):
        life = research_store.load_digital_life(life_id)
        if life is None:
            raise HTTPException(status_code=404, detail="digital life not found")
        return life.status()


    return app
