from __future__ import annotations
import os
from .service import ResearchAPIService
from ..research_execution import ResearchExecutionService

def create_app(service: ResearchAPIService, intelligence=None, execution: ResearchExecutionService | None = None, mug=None, world=None, discovery=None):
    try:
        from fastapi import FastAPI, HTTPException, Query
        from fastapi.middleware.cors import CORSMiddleware
    except ImportError as exc:
        raise RuntimeError("Install the web extra to run the production API") from exc
    app=FastAPI(title="LAAP Mathematical Research OS",version="2.2.0",docs_url="/docs",redoc_url="/redoc")
    cors_origins=[o.strip() for o in os.getenv("LAAP_CORS_ORIGINS","").split(",") if o.strip()]
    if cors_origins:
        app.add_middleware(CORSMiddleware,allow_origins=cors_origins,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
    @app.get("/health")
    async def health(): return {"status":"ok","version":"2.2.0","mug":mug is not None,"world":world is not None,"discovery":discovery is not None}
    @app.get("/ready")
    async def ready(): return {"status":"ready","intelligence":intelligence is not None,"discovery":discovery is not None}
    @app.get("/api/v1/dashboard")
    async def dashboard():
        from .dashboard import dashboard_snapshot
        return dashboard_snapshot(service.graph,getattr(service,"memory",None))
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
    return app
