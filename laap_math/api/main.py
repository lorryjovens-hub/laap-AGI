from __future__ import annotations

from .app import create_app
from .service import ResearchAPIService
from ..graph import MathematicalUniverseGraph

graph = MathematicalUniverseGraph()
service = ResearchAPIService(graph)
app = create_app(service)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("laap_math.api.main:app", host="0.0.0.0", port=8000)
