from __future__ import annotations
from .service import ResearchAPIService

def create_app(service: ResearchAPIService):
    try:
        from fastapi import FastAPI, HTTPException, Query
    except ImportError as exc:
        raise RuntimeError("Install the web extra to run the production API") from exc
    app = FastAPI(title="LAAP Mathematical Research OS", version="0.5.0")
    @app.get("/health")
    async def health(): return {"status":"ok","version":"0.5.0"}
    @app.get("/api/v1/dashboard")
    async def dashboard():
        from .dashboard import dashboard_snapshot
        return dashboard_snapshot(service.graph, getattr(service,"memory",None))
    @app.get("/api/v1/entities/{entity_id}")
    async def entity(entity_id: str):
        value=service.entity(entity_id)
        if value is None: raise HTTPException(status_code=404,detail="entity not found")
        return value
    @app.get("/api/v1/search")
    async def search(q: str, limit: int = Query(20,ge=1,le=100)):
        from .schemas import SearchRequest
        return service.search(SearchRequest(q,limit)).__dict__
    return app
